from importlib import import_module


def test_second_stage_failure_stops_remaining_stages_and_report() -> None:
    agents = import_module("app.agents")
    runtime = import_module("app.runtime")
    executed: list[str] = []

    def run_stage(stage_name: str) -> object:
        executed.append(stage_name)
        if stage_name == "code_analysis":
            return agents.AgentResult(
                role="源码分析 Agent",
                status="failed",
                summary="受控规则解析失败。",
                failure_code="rule_parse_failed",
            )
        return agents.AgentResult(role="环境检查 Agent", status="success", summary="完成")

    result = runtime.execute_stage_plan(run_stage)

    assert result.project_status == "failed"
    assert result.failure_code == "rule_parse_failed"
    assert result.executed_stages == ("environment_scan", "code_analysis")
    assert executed == ["environment_scan", "code_analysis"]
    assert "vulnerability_verify" not in result.executed_stages
    assert "report_generate" not in result.executed_stages
