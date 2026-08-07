"""记录项目与阶段的运行时间线和失败原因。"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0006_runtime_state"
down_revision: str | None = "0005_agent_runs"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("security_projects", sa.Column("started_at", sa.DateTime(), nullable=True))
    op.add_column("security_projects", sa.Column("finished_at", sa.DateTime(), nullable=True))
    op.add_column("security_projects", sa.Column("failure_code", sa.String(64), nullable=True))
    op.add_column("assessment_stages", sa.Column("position", sa.Integer(), nullable=True))
    op.add_column("assessment_stages", sa.Column("started_at", sa.DateTime(), nullable=True))
    op.add_column("assessment_stages", sa.Column("finished_at", sa.DateTime(), nullable=True))
    op.add_column("assessment_stages", sa.Column("failure_code", sa.String(64), nullable=True))


def downgrade() -> None:
    op.drop_column("assessment_stages", "failure_code")
    op.drop_column("assessment_stages", "finished_at")
    op.drop_column("assessment_stages", "started_at")
    op.drop_column("assessment_stages", "position")
    op.drop_column("security_projects", "failure_code")
    op.drop_column("security_projects", "finished_at")
    op.drop_column("security_projects", "started_at")
