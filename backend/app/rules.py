"""只读、确定性的课程夹具规则。

静态匹配只表示风险线索；只有登记夹具内的预定义规则及其明确证据，才允许形成 verified 结论。
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ProposedFinding:
    status: str
    severity: str
    rule_id: str
    location: str
    evidence: str
    recommendation: str


class FindingPolicyError(ValueError):
    """发现状态或验证证据不符合受控评估策略。"""


def detect_development_mode(location: str, content: str) -> ProposedFinding:
    """静态规则只报告线索，绝不把文本匹配直接升级为 verified。"""
    if "DEBUG = True" not in content:
        raise FindingPolicyError("rule_not_matched")
    return ProposedFinding(
        status="suspected",
        severity="medium",
        rule_id="config.development_mode",
        location=location,
        evidence="静态规则匹配到开发模式配置，需要受控验证或人工复核。",
        recommendation="生产环境关闭开发模式并使用显式配置。",
    )


def verify_fixture_finding(source_id: str, rule_id: str, location: str, evidence: str) -> ProposedFinding:
    """验证资格来自固定夹具和固定规则，而不是调用方的自然语言判断。"""
    if source_id != "demo_source":
        raise FindingPolicyError("source_not_verifiable")
    if rule_id != "fixture.development_mode":
        raise FindingPolicyError("rule_not_verifiable")
    if not evidence.strip():
        raise FindingPolicyError("verification_evidence_required")
    return ProposedFinding(
        status="verified",
        severity="medium",
        rule_id=rule_id,
        location=location,
        evidence=evidence,
        recommendation="生产环境关闭开发模式并使用显式配置。",
    )
