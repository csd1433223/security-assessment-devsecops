from importlib import import_module


def test_agents_keep_the_six_declared_roles_and_return_summaries() -> None:
    agents = import_module("app.agents")

    assert agents.AGENT_ROLES == (
        "协调 Agent",
        "环境检查 Agent",
        "源码分析 Agent",
        "受控验证 Agent",
        "报告 Agent",
        "运行与审计 Agent",
    )
    coordinator = agents.run_coordinator_agent()
    environment = agents.run_environment_agent(file_count=2, size_bytes=120)
    report = agents.run_report_agent(finding_count=2, unresolved_count=1)
    audit = agents.run_runtime_audit_agent()

    assert coordinator.role == "协调 Agent"
    assert "固定顺序" in coordinator.summary
    assert environment.status == "success"
    assert "2" in environment.summary
    assert audit.status == "success"
    assert "无网络" in audit.summary
    assert report.role == "报告 Agent"
    assert "2 条发现" in report.summary


def test_code_and_controlled_verify_agents_preserve_finding_evidence_boundary() -> None:
    agents = import_module("app.agents")

    code = agents.run_code_agent("settings.py", "DEBUG = True\n")
    verified = agents.run_controlled_verify_agent(
        source_id="demo_source",
        location="settings.py",
        evidence="课程夹具的配置规则确认 DEBUG = True。",
    )

    assert code.findings[0].status == "suspected"
    assert verified.findings[0].status == "verified"


def test_model_explanation_enriches_human_summary_but_never_changes_findings() -> None:
    agents = import_module("app.agents")

    class FakeModel:
        is_available = True

        def explain(self, role: str, facts: dict[str, object]) -> object:
            assert role == "源码分析 Agent"
            assert facts == {"rule_matches": ["config.development_mode"]}
            return type("Explanation", (), {"summary": "模型说明：需要人工确认部署环境。", "recommendations": ("关闭开发模式",)})()

    original = agents.run_code_agent("settings.py", "DEBUG = True\n")
    enriched = agents.enrich_with_model(original, FakeModel(), {"rule_matches": ["config.development_mode"]})

    assert enriched.model_mode == "deepseek"
    assert "模型说明" in enriched.summary
    assert enriched.findings == original.findings
    assert enriched.findings[0].status == "suspected"
