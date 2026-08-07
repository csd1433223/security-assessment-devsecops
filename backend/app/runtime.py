"""受控阶段调度器。

运行时只接收已定义的阶段名和受控 Agent 结果；它不执行 Shell、不创建网络连接，也不能跳过失败阶段。
"""

from collections.abc import Callable
from dataclasses import dataclass

from app.agents import AgentResult
from app.domain import STAGE_ORDER


@dataclass(frozen=True)
class RuntimeResult:
    project_status: str
    executed_stages: tuple[str, ...]
    failure_code: str | None = None


def execute_stage_plan(run_stage: Callable[[str], AgentResult]) -> RuntimeResult:
    """按固定顺序执行，首个失败立即终止，报告阶段不会被补跑。"""
    executed: list[str] = []
    for stage_name in STAGE_ORDER:
        result = run_stage(stage_name)
        executed.append(stage_name)
        if result.status == "failed":
            return RuntimeResult(
                project_status="failed",
                executed_stages=tuple(executed),
                failure_code=result.failure_code or "stage_failed",
            )
        if result.status == "stopped":
            return RuntimeResult(project_status="stopped", executed_stages=tuple(executed))
    return RuntimeResult(project_status="completed", executed_stages=tuple(executed))
