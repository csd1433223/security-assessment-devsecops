"""受控评估中的角色适配层。

这些函数只组合本项目的确定性规则和脱敏摘要；没有网络、Shell、模型或宿主机工具调用。
"""

from dataclasses import dataclass, replace
from typing import Any, Protocol

from app.deepseek_client import ModelResponseError
from app.rules import ProposedFinding, detect_development_mode, verify_fixture_finding

AGENT_ROLES: tuple[str, ...] = (
    "协调 Agent",
    "环境检查 Agent",
    "源码分析 Agent",
    "受控验证 Agent",
    "报告 Agent",
    "运行与审计 Agent",
)


@dataclass(frozen=True)
class AgentResult:
    role: str
    status: str
    summary: str
    findings: tuple[ProposedFinding, ...] = ()
    failure_code: str | None = None
    model_mode: str = "deterministic"
    model_status: str = "not_requested"


class ExplanationClient(Protocol):
    is_available: bool

    def explain(self, role: str, facts: dict[str, Any]) -> Any: ...


def enrich_with_model(result: AgentResult, client: ExplanationClient, facts: dict[str, Any]) -> AgentResult:
    """模型只补充面向人的说明；发现、阶段状态与 verified 权限保持不变。"""
    if not client.is_available:
        return replace(result, model_mode="deterministic_fallback", model_status="not_configured")
    try:
        explanation = client.explain(result.role, facts)
    except ModelResponseError:
        return replace(result, model_mode="deterministic_fallback", model_status="request_failed")
    recommendations = "；".join(explanation.recommendations)
    summary = explanation.summary if not recommendations else f"{explanation.summary} 建议：{recommendations}"
    return replace(result, summary=summary, model_mode="deepseek", model_status="success")


def run_coordinator_agent() -> AgentResult:
    return AgentResult(
        role="协调 Agent",
        status="success",
        summary="已确认授权边界，并按固定顺序调度四个受控阶段。",
    )


def run_environment_agent(file_count: int, size_bytes: int) -> AgentResult:
    return AgentResult(
        role="环境检查 Agent",
        status="success",
        summary=f"受控源码清单：{file_count} 个文件，{size_bytes} 字节。",
    )


def run_code_agent(location: str, content: str) -> AgentResult:
    finding = detect_development_mode(location, content)
    return AgentResult(
        role="源码分析 Agent",
        status="success",
        summary="静态配置规则产生风险线索，尚未升级为已验证结论。",
        findings=(finding,),
    )


def run_controlled_verify_agent(source_id: str, location: str, evidence: str) -> AgentResult:
    finding = verify_fixture_finding(source_id, "fixture.development_mode", location, evidence)
    return AgentResult(
        role="受控验证 Agent",
        status="success",
        summary="课程夹具中的预定义确定性验证完成。",
        findings=(finding,),
    )


def run_report_agent(finding_count: int, unresolved_count: int) -> AgentResult:
    """报告 Agent 只汇总已经形成的结构化证据，不能补写或升级结论。"""
    return AgentResult(
        role="报告 Agent",
        status="success",
        summary=f"已汇总 {finding_count} 条发现；{unresolved_count} 项需要人工复核。",
    )


def run_runtime_audit_agent() -> AgentResult:
    return AgentResult(
        role="运行与审计 Agent",
        status="success",
        summary="受控边界：只读夹具、无网络、无 Docker Socket、无任意 Shell。",
    )
