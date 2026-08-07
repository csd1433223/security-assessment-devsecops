from fastapi.testclient import TestClient

from app.agents import AgentResult
from app.main import create_app

EXPECTED_STAGE_ORDER = [
    "environment_scan",
    "code_analysis",
    "vulnerability_verify",
    "report_generate",
]


def demo_headers(client: TestClient, name: str) -> dict[str, str]:
    response = client.post("/api/v1/security/auth/demo-login", json={"display_name": name})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_cors_allows_local_vite_on_127_0_0_1_port_5176() -> None:
    app = create_app(database_url="sqlite+pysqlite://")
    client = TestClient(app)

    response = client.options(
        "/api/v1/security/auth/demo-login",
        headers={"Origin": "http://127.0.0.1:5176", "Access-Control-Request-Method": "POST"},
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:5176"


def test_only_registered_authorized_fixture_can_run_to_report() -> None:
    app = create_app(database_url="sqlite+pysqlite://")
    app.state.database.create_all()
    client = TestClient(app)
    headers = demo_headers(client, "Ada")
    rejected = client.post("/api/v1/security/projects", headers=headers, json={"source_type": "path", "source_ref": "/tmp", "authorized": True})
    assert rejected.status_code == 400
    created = client.post("/api/v1/security/projects", headers=headers, json={"source_type": "demo_source", "source_ref": "demo_source", "authorized": True})
    assert created.status_code == 201
    project = created.json()
    completed = client.post(f"/api/v1/security/projects/{project['id']}/start", headers=headers)
    assert completed.status_code == 200
    assert completed.json()["status"] == "completed"
    assert [stage["name"] for stage in completed.json()["stages"]] == EXPECTED_STAGE_ORDER
    assert [stage["status"] for stage in completed.json()["stages"]] == ["success"] * 4
    assert {finding["status"] for finding in completed.json()["findings"]} == {"suspected", "verified"}
    assert client.post(f"/api/v1/security/projects/{project['id']}/start", headers=headers).status_code == 409


def test_every_stage_emits_running_then_success_events() -> None:
    app = create_app(database_url="sqlite+pysqlite://")
    app.state.database.create_all()
    client = TestClient(app)
    headers = demo_headers(client, "Ada")
    created = client.post(
        "/api/v1/security/projects",
        headers=headers,
        json={"source_type": "demo_source", "source_ref": "demo_source", "authorized": True},
    ).json()

    completed = client.post(f"/api/v1/security/projects/{created['id']}/start", headers=headers).json()

    stage_events = [event["payload"] for event in completed["events"] if event["type"] == "stage.status"]
    assert stage_events == [
        {"stage": stage_name, "status": stage_status, "agent": agent_name}
        for stage_name, agent_name in zip(EXPECTED_STAGE_ORDER, ["环境检查 Agent", "源码分析 Agent", "受控验证 Agent", "报告 Agent"], strict=True)
        for stage_status in ("running", "success")
    ]
    agent_roles = {
        item["payload"]["role"]
        for item in completed["events"]
        if item["type"] == "agent.status"
    }
    assert agent_roles == {
        "协调 Agent",
        "环境检查 Agent",
        "源码分析 Agent",
        "受控验证 Agent",
        "报告 Agent",
        "运行与审计 Agent",
    }


def test_enabled_model_enriches_all_six_roles_without_changing_verified_gate() -> None:
    class FakeModel:
        is_available = True

        def __init__(self) -> None:
            self.roles: list[str] = []

        def explain(self, role: str, _: object) -> object:
            self.roles.append(role)
            return type("Explanation", (), {"summary": f"{role} 的模型说明", "recommendations": ()})()

    model = FakeModel()
    app = create_app(database_url="sqlite+pysqlite://", model_client=model)
    app.state.database.create_all()
    client = TestClient(app)
    headers = demo_headers(client, "Ada")
    project = client.post(
        "/api/v1/security/projects",
        headers=headers,
        json={"source_type": "demo_source", "source_ref": "demo_source", "authorized": True},
    ).json()

    completed = client.post(f"/api/v1/security/projects/{project['id']}/start", headers=headers).json()

    assert model.roles == ["协调 Agent", "运行与审计 Agent", "环境检查 Agent", "源码分析 Agent", "受控验证 Agent", "报告 Agent"]
    assert {finding["status"] for finding in completed["findings"]} == {"suspected", "verified"}
    model_events = [event for event in completed["events"] if event["type"] == "agent.status"]
    assert all(event["payload"]["model_mode"] == "deepseek" for event in model_events)


def test_failed_stage_stops_api_workflow_without_report() -> None:
    app = create_app(
        database_url="sqlite+pysqlite://",
        stage_result_overrides={
            "code_analysis": AgentResult(
                role="源码分析 Agent",
                status="failed",
                summary="受控规则解析失败。",
                failure_code="rule_parse_failed",
            )
        },
    )
    app.state.database.create_all()
    client = TestClient(app)
    headers = demo_headers(client, "Ada")
    created = client.post(
        "/api/v1/security/projects",
        headers=headers,
        json={"source_type": "demo_source", "source_ref": "demo_source", "authorized": True},
    ).json()

    failed = client.post(f"/api/v1/security/projects/{created['id']}/start", headers=headers)

    assert failed.status_code == 200
    payload = failed.json()
    assert payload["status"] == "failed"
    assert payload["started_at"] is not None
    assert payload["finished_at"] is not None
    assert payload["failure_code"] == "rule_parse_failed"
    assert [(stage["name"], stage["status"]) for stage in payload["stages"]] == [
        ("environment_scan", "success"),
        ("code_analysis", "failed"),
        ("vulnerability_verify", "stopped"),
        ("report_generate", "stopped"),
    ]
    assert not any(event["type"] == "report.ready" for event in payload["events"])
    assert any(event["type"] == "project.failed" and event["payload"]["failure_code"] == "rule_parse_failed" for event in payload["events"])


def test_unavailable_docker_fails_before_any_stage_starts() -> None:
    app = create_app(database_url="sqlite+pysqlite://", docker_available=lambda: False)
    app.state.database.create_all()
    client = TestClient(app)
    headers = demo_headers(client, "Ada")
    created = client.post(
        "/api/v1/security/projects",
        headers=headers,
        json={"source_type": "demo_source", "source_ref": "demo_source", "authorized": True},
    ).json()

    failed = client.post(f"/api/v1/security/projects/{created['id']}/start", headers=headers).json()

    assert failed["status"] == "failed"
    assert failed["started_at"] is None
    assert failed["finished_at"] is not None
    assert failed["failure_code"] == "docker_unavailable"
    assert [stage["status"] for stage in failed["stages"]] == ["stopped"] * 4
    assert any(event["type"] == "runtime.docker_unavailable" for event in failed["events"])
    assert not any(event["type"] == "stage.status" and event["payload"]["status"] == "running" for event in failed["events"])
def test_created_project_can_be_stopped_and_cannot_start_afterward() -> None:
    app = create_app(database_url="sqlite+pysqlite://")
    app.state.database.create_all()
    client = TestClient(app)
    created = client.post(
        "/api/v1/security/projects",
        json={"source_type": "demo_source", "source_ref": "demo_source", "authorized": True},
    ).json()

    stopped = client.post(f"/api/v1/security/projects/{created['id']}/stop")

    assert stopped.status_code == 200
    assert stopped.json()["status"] == "stopped"
    assert [stage["name"] for stage in stopped.json()["stages"]] == EXPECTED_STAGE_ORDER
    assert [stage["status"] for stage in stopped.json()["stages"]] == ["stopped"] * 4
    assert not any(event["type"] == "report.ready" for event in stopped.json()["events"])
    assert client.post(f"/api/v1/security/projects/{created['id']}/start").status_code == 409


def test_completed_project_exposes_a_boundary_preserving_html_report() -> None:
    app = create_app(database_url="sqlite+pysqlite://")
    app.state.database.create_all()
    client = TestClient(app)
    created = client.post("/api/v1/security/projects", json={"source_type": "demo_source", "source_ref": "demo_source", "authorized": True}).json()
    client.post(f"/api/v1/security/projects/{created['id']}/start")

    report = client.get(f"/api/v1/security/projects/{created['id']}/report")

    assert report.status_code == 200
    assert "只读夹具" in report.text
    assert "开发模式配置" in report.text
    assert "阶段执行时间线" in report.text
    assert "资源与范围限制" in report.text
    assert "未完成项" in report.text
    assert "payload" not in report.text.lower()


def test_websocket_replays_existing_events_without_starting_a_project() -> None:
    app = create_app(database_url="sqlite+pysqlite://")
    app.state.database.create_all()
    client = TestClient(app)
    login = client.post("/api/v1/security/auth/demo-login", json={"display_name": "Ada"}).json()
    headers = {"Authorization": f"Bearer {login['access_token']}"}
    created = client.post("/api/v1/security/projects", headers=headers, json={"source_type": "demo_source", "source_ref": "demo_source", "authorized": True}).json()

    with client.websocket_connect(f"/api/v1/security/projects/{created['id']}/stream?token={login['access_token']}&after_seq=0") as socket:
        event = socket.receive_json()

    assert event["seq"] == 1
    assert event["type"] == "project.status"
    assert client.get(f"/api/v1/security/projects/{created['id']}/events?after_seq=0", headers=headers).json() == [event]


def test_only_stopped_project_can_be_deleted() -> None:
    app = create_app(database_url="sqlite+pysqlite://")
    app.state.database.create_all()
    client = TestClient(app)
    created = client.post("/api/v1/security/projects", json={"source_type": "demo_source", "source_ref": "demo_source", "authorized": True}).json()

    assert client.delete(f"/api/v1/security/projects/{created['id']}").status_code == 409
    assert client.post(f"/api/v1/security/projects/{created['id']}/stop").status_code == 200
    assert client.delete(f"/api/v1/security/projects/{created['id']}").status_code == 204
    assert client.get(f"/api/v1/security/projects/{created['id']}").status_code == 404


def test_demo_user_cannot_read_another_users_project() -> None:
    app = create_app(database_url="sqlite+pysqlite://")
    app.state.database.create_all()
    client = TestClient(app)
    ada = demo_headers(client, "Ada")
    lin = demo_headers(client, "Lin")
    created = client.post("/api/v1/security/projects", headers=ada, json={"source_type": "demo_source", "source_ref": "demo_source", "authorized": True}).json()

    response = client.get(f"/api/v1/security/projects/{created['id']}", headers=lin)

    assert response.status_code == 403
