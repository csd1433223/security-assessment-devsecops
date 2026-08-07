from importlib import import_module

import pytest


def test_static_rule_only_creates_suspected_finding() -> None:
    rules = import_module("app.rules")

    finding = rules.detect_development_mode("settings.py", "DEBUG = True\n")

    assert finding.status == "suspected"
    assert finding.rule_id == "config.development_mode"
    assert finding.location == "settings.py"
    assert finding.evidence


def test_only_registered_fixture_rule_with_evidence_can_be_verified() -> None:
    rules = import_module("app.rules")

    verified = rules.verify_fixture_finding(
        source_id="demo_source",
        rule_id="fixture.development_mode",
        location="settings.py",
        evidence="课程夹具的配置规则确认 DEBUG = True。",
    )

    assert verified.status == "verified"
    with pytest.raises(rules.FindingPolicyError):
        rules.verify_fixture_finding("unregistered", "fixture.development_mode", "settings.py", "证据")
    with pytest.raises(rules.FindingPolicyError):
        rules.verify_fixture_finding("demo_source", "config.development_mode", "settings.py", "证据")
    with pytest.raises(rules.FindingPolicyError):
        rules.verify_fixture_finding("demo_source", "fixture.development_mode", "settings.py", "")
