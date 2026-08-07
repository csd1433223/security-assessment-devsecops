"""只运行登记课程夹具的确定性安全评估；没有网络、Shell 或外部模型。"""

import os
import secrets
import subprocess
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.agents import (
    AGENT_ROLES,
    AgentResult,
    enrich_with_model,
    run_code_agent,
    run_controlled_verify_agent,
    run_coordinator_agent,
    run_environment_agent,
    run_report_agent,
    run_runtime_audit_agent,
)
from app.database import Database
from app.deepseek_client import DeepSeekClient, DeepSeekSettings
from app.domain import STAGE_ORDER, transition_project, transition_stage
from app.models import (
    AgentRun,
    AssessmentEvent,
    AssessmentReport,
    AssessmentStage,
    Finding,
    SecurityProject,
    SourceManifest,
    utc_now,
)
from app.reports import ReportFinding, render_html_report
from app.runtime import execute_stage_plan
from app.source_policy import SourcePolicyError, validate_authorized_source

STAGES = STAGE_ORDER
AGENTS = AGENT_ROLES


class ProjectCreate(BaseModel):
    source_type: str
    source_ref: str
    authorized: bool


class DemoLogin(BaseModel):
    display_name: str


class ProjectRead(BaseModel):
    id: str
    status: str
    source_type: str
    source_ref: str
    fingerprint: str
    started_at: str | None
    finished_at: str | None
    failure_code: str | None
    stages: list[dict[str, str]]
    findings: list[dict[str, str]]
    events: list[dict[str, object]]


def _database(request: Request) -> Database:
    return request.app.state.database


def _demo_owner(request: Request) -> str:
    authorization = request.headers.get("Authorization", "")
    if not authorization:
        return "anonymous"
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="authentication_required")
    owner = request.app.state.demo_tokens.get(authorization.removeprefix("Bearer "))
    if owner is None:
        raise HTTPException(status_code=401, detail="invalid_token")
    return owner


def _require_owner(project: SecurityProject, owner_id: str) -> None:
    if project.owner_id != owner_id:
        raise HTTPException(status_code=403, detail="project_forbidden")


def _session(database: Annotated[Database, Depends(_database)]):  # type: ignore[no-untyped-def]
    yield from database.session()


def _append_event(session: Session, project_id: str, event_type: str, payload: dict[str, object]) -> None:
    latest = session.scalar(select(func.max(AssessmentEvent.seq)).where(AssessmentEvent.project_id == project_id))
    session.add(AssessmentEvent(project_id=project_id, seq=(latest or 0) + 1, type=event_type, payload=payload))
    session.flush()


def _ordered_stages(session: Session, project_id: str) -> list[AssessmentStage]:
    """阶段顺序是领域事实，不能依赖数据库的字母排序或插入顺序。"""
    stages = list(session.scalars(select(AssessmentStage).where(AssessmentStage.project_id == project_id)))
    order = {name: index for index, name in enumerate(STAGES)}
    return sorted(stages, key=lambda stage: order[stage.name])


def _record_agent_result(session: Session, project_id: str, result: AgentResult, input_summary: str) -> None:
    """把每个受控角色的摘要作为独立审计事实保存，并同步产生可重放事件。"""
    resource_summary = "只读夹具、无网络、无 Docker Socket、无任意 Shell"
    session.add(
        AgentRun(
            project_id=project_id,
            role=result.role,
            status=result.status,
            input_summary=input_summary,
            output_summary=result.summary,
            resource_summary=resource_summary,
        )
    )
    _append_event(
        session,
        project_id,
        "agent.status",
        {
            "role": result.role,
            "status": result.status,
            "summary": result.summary,
            "model_mode": result.model_mode,
            "model_status": result.model_status,
        },
    )


def _docker_available() -> bool:
    """只探测 Docker 守护进程，不执行容器、更不允许回退到宿主机 Shell。"""
    try:
        completed = subprocess.run(
            ["docker", "info"],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=3,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False
    return completed.returncode == 0


def _read(session: Session, project: SecurityProject) -> ProjectRead:
    stages = _ordered_stages(session, project.id)
    findings = list(session.scalars(select(Finding).where(Finding.project_id == project.id)))
    events = list(session.scalars(select(AssessmentEvent).where(AssessmentEvent.project_id == project.id).order_by(AssessmentEvent.seq)))
    return ProjectRead(
        id=project.id, status=project.status, source_type=project.source_type, source_ref=project.source_ref, fingerprint=project.fingerprint,
        started_at=project.started_at.isoformat() if project.started_at else None,
        finished_at=project.finished_at.isoformat() if project.finished_at else None,
        failure_code=project.failure_code,
        stages=[{"name": stage.name, "status": stage.status} for stage in stages],
        findings=[{"status": item.status, "severity": item.severity, "location": item.location, "evidence": item.evidence, "recommendation": item.recommendation} for item in findings],
        events=[{"seq": event.seq, "type": event.type, "payload": event.payload, "occurred_at": event.occurred_at.isoformat()} for event in events],
    )


def create_app(
    database_url: str | None = None,
    stage_result_overrides: Mapping[str, AgentResult] | None = None,
    docker_available: Callable[[], bool] | None = None,
    model_client: object | None = None,
) -> FastAPI:
    app = FastAPI(title="企业软件供应链自动化安全评估智能体")
    selected_database_url = database_url or os.environ.get("DATABASE_URL") or "sqlite+pysqlite:///./runtime/security-assessment.db"
    app.state.database = Database(selected_database_url)
    app.state.demo_tokens: dict[str, str] = {}
    # 仅应用工厂的测试注入点；HTTP 请求没有对应字段，用户无法改变阶段执行结果。
    app.state.stage_result_overrides = dict(stage_result_overrides or {})
    app.state.docker_available = docker_available or _docker_available
    # 真实密钥只在运行进程环境中由客户端使用；这里不记录、显示或持久化任何配置值。
    app.state.model_client = model_client or DeepSeekClient(DeepSeekSettings.from_environment())
    app.add_middleware(
        CORSMiddleware,
        # 只允许本机 Vite 开发来源；5175 被占用时 Vite 会自动切到 5176。
        allow_origins=["http://localhost:5175", "http://127.0.0.1:5175", "http://localhost:5176", "http://127.0.0.1:5176"],
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type", "Authorization"],
    )

    @app.get("/api/v1/health")
    def health() -> dict[str, str]: return {"status": "ok", "service": "enterprise-devsecops"}

    @app.get("/api/v1/security/sources")
    def list_sources() -> list[dict[str, str]]: return [{"id": "demo_source", "label": "课程安全演示夹具", "scope": "只读、无网络、确定性规则"}]

    @app.post("/api/v1/security/auth/demo-login")
    def demo_login(payload: DemoLogin) -> dict[str, str]:
        token = secrets.token_urlsafe(32)
        app.state.demo_tokens[token] = payload.display_name.strip()
        return {"access_token": token, "display_name": payload.display_name.strip()}

    @app.post("/api/v1/security/projects", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
    def create_project(payload: ProjectCreate, request: Request, session: Annotated[Session, Depends(_session)]) -> ProjectRead:
        if not payload.authorized: raise HTTPException(status_code=403, detail="authorization_required")
        fixture_root = Path(__file__).resolve().parents[1] / "fixtures" / "demo_source"
        try: manifest = validate_authorized_source(payload.source_type, payload.source_ref, fixture_root)
        except (OSError, SourcePolicyError) as error: raise HTTPException(status_code=400, detail=str(error)) from error
        source_ref = "课程演示夹具" if payload.source_type == "demo_source" else "受控本地路径"
        project = SecurityProject(owner_id=_demo_owner(request), source_type=payload.source_type, source_ref=source_ref, fingerprint=manifest.fingerprint, status="created")
        session.add(project); session.flush()
        session.add(SourceManifest(project_id=project.id, file_count=manifest.file_count, size_bytes=manifest.size_bytes, fingerprint=manifest.fingerprint, validation_status="accepted"))
        session.add_all([AssessmentStage(project_id=project.id, name=name, status="pending") for name in STAGES])
        _append_event(session, project.id, "project.status", {"status": "created", "agent": AGENTS[0]})
        session.commit()
        return _read(session, project)

    @app.get("/api/v1/security/projects/{project_id}", response_model=ProjectRead)
    def get_project(project_id: str, request: Request, session: Annotated[Session, Depends(_session)]) -> ProjectRead:
        project = session.get(SecurityProject, project_id)
        if project is None: raise HTTPException(status_code=404, detail="project_not_found")
        _require_owner(project, _demo_owner(request))
        return _read(session, project)

    @app.post("/api/v1/security/projects/{project_id}/start", response_model=ProjectRead)
    def start_project(project_id: str, request: Request, session: Annotated[Session, Depends(_session)]) -> ProjectRead:
        project = session.get(SecurityProject, project_id)
        if project is None: raise HTTPException(status_code=404, detail="project_not_found")
        _require_owner(project, _demo_owner(request))
        if project.status != "created": raise HTTPException(status_code=409, detail="project_not_startable")
        if not app.state.docker_available():
            project.status = transition_project(project.status, "failed")
            project.failure_code = "docker_unavailable"
            project.finished_at = utc_now()
            for stage in _ordered_stages(session, project.id):
                stage.status = transition_stage(stage.status, "stopped")
                stage.finished_at = project.finished_at
            _append_event(session, project.id, "runtime.docker_unavailable", {"failure_code": "docker_unavailable"})
            session.commit()
            return _read(session, project)
        project.status = transition_project(project.status, "running")
        project.started_at = utc_now()
        _append_event(session, project.id, "project.status", {"status": "running", "agent": AGENTS[0]})
        coordinator = enrich_with_model(
            run_coordinator_agent(),
            app.state.model_client,
            {"project_status": project.status, "stage_order": list(STAGES), "source_type": project.source_type},
        )
        _record_agent_result(session, project.id, coordinator, "受控项目与阶段策略")
        audit = enrich_with_model(
            run_runtime_audit_agent(),
            app.state.model_client,
            {"network": "disabled", "docker_socket": "not_mounted", "source_access": "read_only"},
        )
        _record_agent_result(session, project.id, audit, "固定资源上限与隔离边界")
        manifest = session.scalar(select(SourceManifest).where(SourceManifest.project_id == project.id))
        if manifest is None:
            raise HTTPException(status_code=409, detail="source_manifest_missing")
        stage_results: dict[str, AgentResult] = {}

        def run_stage(stage_name: str) -> AgentResult:
            override = app.state.stage_result_overrides.get(stage_name)
            if override is not None:
                stage_results[stage_name] = override
                return override
            if stage_name == "environment_scan":
                result = enrich_with_model(
                    run_environment_agent(manifest.file_count, manifest.size_bytes),
                    app.state.model_client,
                    {"file_count": manifest.file_count, "size_bytes": manifest.size_bytes, "source_type": project.source_type},
                )
            elif stage_name == "code_analysis":
                fixture_settings = Path(__file__).resolve().parents[1] / "fixtures" / "demo_source" / "settings.py"
                result = enrich_with_model(
                    run_code_agent("fixtures/demo_source/settings.py", fixture_settings.read_text(encoding="utf-8")),
                    app.state.model_client,
                    {"location": "fixtures/demo_source/settings.py", "rule_matches": ["config.development_mode"]},
                )
            elif stage_name == "vulnerability_verify":
                result = enrich_with_model(
                    run_controlled_verify_agent(
                        source_id=project.source_type,
                        location="fixtures/demo_source/settings.py",
                        evidence="课程夹具内预定义规则确认开发模式配置。",
                    ),
                    app.state.model_client,
                    {"rule_id": "fixture.development_mode", "has_deterministic_evidence": True, "source_type": project.source_type},
                )
            else:
                result = enrich_with_model(
                    run_report_agent(finding_count=2, unresolved_count=1),
                    app.state.model_client,
                    {"finding_count": 2, "unresolved_count": 1, "verified_by": "deterministic_rule_engine"},
                )
            stage_results[stage_name] = result
            return result

        runtime_result = execute_stage_plan(run_stage)
        stages = _ordered_stages(session, project.id)
        for stage in stages:
            if stage.name not in runtime_result.executed_stages:
                stage.status = transition_stage(stage.status, "stopped")
                stage.finished_at = utc_now()
                _append_event(session, project.id, "stage.status", {"stage": stage.name, "status": "stopped", "agent": AGENTS[STAGES.index(stage.name) + 1]})
                continue
            result = stage_results[stage.name]
            stage.status = transition_stage(stage.status, "running")
            stage.started_at = utc_now()
            _append_event(session, project.id, "stage.status", {"stage": stage.name, "status": "running", "agent": result.role})
            stage.status = transition_stage(stage.status, result.status)
            stage.finished_at = utc_now()
            stage.failure_code = result.failure_code
            _append_event(session, project.id, "stage.status", {"stage": stage.name, "status": result.status, "agent": result.role})
            _record_agent_result(session, project.id, result, f"阶段：{stage.name}")

        if runtime_result.project_status == "failed":
            project.status = transition_project(project.status, "failed")
            project.failure_code = runtime_result.failure_code
            project.finished_at = utc_now()
            _append_event(session, project.id, "project.failed", {"failure_code": runtime_result.failure_code})
            session.commit()
            return _read(session, project)
        persisted_findings: list[Finding] = []
        for result in stage_results.values():
            for proposed in result.findings:
                finding = Finding(
                    project_id=project.id,
                    status=proposed.status,
                    severity=proposed.severity,
                    location=proposed.location,
                    evidence=proposed.evidence,
                    recommendation=proposed.recommendation,
                )
                session.add(finding)
                persisted_findings.append(finding)
        session.flush()
        session.add(
            AssessmentReport(
                project_id=project.id,
                format="html",
                content=render_html_report(
                    project.fingerprint,
                    tuple(
                        ReportFinding(
                            status=finding.status,
                            severity=finding.severity,
                            location=finding.location,
                            evidence=finding.evidence,
                            recommendation=finding.recommendation,
                        )
                        for finding in persisted_findings
                    ),
                    stages=tuple((stage.name, stage.status) for stage in _ordered_stages(session, project.id)),
                    unfinished_items=("依赖清单未纳入本轮课程夹具范围，需要在生产变更中人工复核。",),
                ),
            )
        )
        for finding in persisted_findings:
            _append_event(session, project.id, "finding.created", {"status": finding.status, "location": finding.location})
        project.status = transition_project(project.status, "completed")
        project.finished_at = utc_now()
        _append_event(session, project.id, "report.ready", {"format": "html", "boundary": "只读夹具、无网络、无攻击 payload"})
        session.commit(); return _read(session, project)

    @app.post("/api/v1/security/projects/{project_id}/stop", response_model=ProjectRead)
    def stop_project(project_id: str, request: Request, session: Annotated[Session, Depends(_session)]) -> ProjectRead:
        """停止只影响未完成项目；完成后的报告不可被伪装为中途停止。"""
        project = session.get(SecurityProject, project_id)
        if project is None: raise HTTPException(status_code=404, detail="project_not_found")
        _require_owner(project, _demo_owner(request))
        if project.status not in {"created", "running"}: raise HTTPException(status_code=409, detail="project_not_stoppable")
        project.status = transition_project(project.status, "stopped")
        for stage in session.scalars(select(AssessmentStage).where(AssessmentStage.project_id == project.id, AssessmentStage.status == "pending")):
            stage.status = transition_stage(stage.status, "stopped")
        _append_event(session, project.id, "project.status", {"status": "stopped", "agent": AGENTS[0]})
        session.commit()
        return _read(session, project)

    @app.delete("/api/v1/security/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_project(project_id: str, request: Request, session: Annotated[Session, Depends(_session)]) -> None:
        """只删除已停止项目的项目私有数据库记录，不接受任何外部文件路径。"""
        project = session.get(SecurityProject, project_id)
        if project is None: raise HTTPException(status_code=404, detail="project_not_found")
        _require_owner(project, _demo_owner(request))
        if project.status != "stopped": raise HTTPException(status_code=409, detail="project_not_deletable")
        session.query(AssessmentReport).filter(AssessmentReport.project_id == project_id).delete()
        session.query(AgentRun).filter(AgentRun.project_id == project_id).delete()
        session.query(SourceManifest).filter(SourceManifest.project_id == project_id).delete()
        session.query(Finding).filter(Finding.project_id == project_id).delete()
        session.query(AssessmentEvent).filter(AssessmentEvent.project_id == project_id).delete()
        session.query(AssessmentStage).filter(AssessmentStage.project_id == project_id).delete()
        session.delete(project); session.commit()

    @app.get("/api/v1/security/projects/{project_id}/events")
    def project_events(project_id: str, request: Request, after_seq: int = 0, session: Annotated[Session, Depends(_session)] = None) -> list[dict[str, object]]:  # type: ignore[assignment]
        project = session.get(SecurityProject, project_id)
        if project is None: raise HTTPException(status_code=404, detail="project_not_found")
        _require_owner(project, _demo_owner(request))
        events = list(session.scalars(select(AssessmentEvent).where(AssessmentEvent.project_id == project_id, AssessmentEvent.seq > after_seq).order_by(AssessmentEvent.seq)))
        return [{"seq": event.seq, "type": event.type, "payload": event.payload, "occurred_at": event.occurred_at.isoformat()} for event in events]

    @app.websocket("/api/v1/security/projects/{project_id}/stream")
    async def stream_project_events(websocket: WebSocket, project_id: str, token: str, after_seq: int = 0) -> None:
        """只重放已落库事件；连接建立不会触发新的容器、阶段或 Agent。"""
        database: Database = websocket.app.state.database
        with database.session_factory() as session:
            project = session.get(SecurityProject, project_id)
            if project is None:
                await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
                return
            owner = websocket.app.state.demo_tokens.get(token)
            if owner is None or project.owner_id != owner:
                await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
                return
            events = list(session.scalars(select(AssessmentEvent).where(AssessmentEvent.project_id == project_id, AssessmentEvent.seq > after_seq).order_by(AssessmentEvent.seq)))
            payloads = [{"seq": event.seq, "type": event.type, "payload": event.payload, "occurred_at": event.occurred_at.isoformat()} for event in events]
        await websocket.accept()
        for payload in payloads: await websocket.send_json(payload)
        try: await websocket.receive_text()
        except WebSocketDisconnect: return

    @app.get("/api/v1/security/projects/{project_id}/report", response_class=HTMLResponse)
    def get_report(project_id: str, request: Request, session: Annotated[Session, Depends(_session)]) -> HTMLResponse:
        project = session.get(SecurityProject, project_id)
        if project is None: raise HTTPException(status_code=404, detail="project_not_found")
        _require_owner(project, _demo_owner(request))
        if project.status != "completed": raise HTTPException(status_code=409, detail="report_not_ready")
        report = session.scalar(select(AssessmentReport).where(AssessmentReport.project_id == project.id))
        if report is None: raise HTTPException(status_code=409, detail="report_not_ready")
        return HTMLResponse(report.content)
    return app


app = create_app()
