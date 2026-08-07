"""受控安全评估的状态与阶段顺序。

这里不负责数据库、HTTP 或 Agent 工具调用，只定义哪些状态变化可以发生。
这样 API、运行时和测试会共享同一份业务事实，避免按字母顺序或临时判断改变流程。
"""

STAGE_ORDER: tuple[str, ...] = (
    "environment_scan",
    "code_analysis",
    "vulnerability_verify",
    "report_generate",
)


class StateTransitionError(ValueError):
    """调用方试图跳过受控评估的必要状态时抛出。"""


PROJECT_TRANSITIONS: dict[str, frozenset[str]] = {
    # Docker 等运行前检查失败时，任务尚未进入阶段也必须诚实地结束为 failed。
    "created": frozenset({"running", "failed", "stopped"}),
    "running": frozenset({"completed", "failed", "stopped"}),
    "completed": frozenset(),
    "failed": frozenset(),
    "stopped": frozenset(),
}

STAGE_TRANSITIONS: dict[str, frozenset[str]] = {
    "pending": frozenset({"running", "stopped"}),
    "running": frozenset({"success", "failed", "stopped"}),
    "success": frozenset(),
    "failed": frozenset(),
    "stopped": frozenset(),
}


def next_stage_name(completed: set[str]) -> str | None:
    """返回唯一允许启动的下一阶段；已完整执行时返回 ``None``。"""
    for name in STAGE_ORDER:
        if name not in completed:
            return name
    return None


def _transition(current: str, target: str, transitions: dict[str, frozenset[str]], kind: str) -> str:
    if target not in transitions.get(current, frozenset()):
        raise StateTransitionError(f"invalid_{kind}_transition:{current}->{target}")
    return target


def transition_project(current: str, target: str) -> str:
    return _transition(current, target, PROJECT_TRANSITIONS, "project")


def transition_stage(current: str, target: str) -> str:
    return _transition(current, target, STAGE_TRANSITIONS, "stage")
