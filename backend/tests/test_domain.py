from importlib import import_module

import pytest


def test_stage_order_is_the_only_allowed_execution_order() -> None:
    domain = import_module("app.domain")

    assert domain.STAGE_ORDER == (
        "environment_scan",
        "code_analysis",
        "vulnerability_verify",
        "report_generate",
    )
    assert domain.next_stage_name(set()) == "environment_scan"
    assert domain.next_stage_name({"environment_scan"}) == "code_analysis"
    assert domain.next_stage_name(set(domain.STAGE_ORDER)) is None


def test_project_and_stage_state_machine_reject_illegal_jumps() -> None:
    domain = import_module("app.domain")

    assert domain.transition_project("created", "running") == "running"
    assert domain.transition_project("created", "failed") == "failed"
    assert domain.transition_stage("pending", "running") == "running"
    assert domain.transition_stage("running", "success") == "success"
    with pytest.raises(domain.StateTransitionError):
        domain.transition_project("created", "completed")
    with pytest.raises(domain.StateTransitionError):
        domain.transition_stage("pending", "success")
