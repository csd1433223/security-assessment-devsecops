"""记录受控 Agent 的脱敏执行摘要。"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0005_agent_runs"
down_revision: str | None = "0004_source_manifest"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table("agent_runs", sa.Column("id", sa.String(36), primary_key=True), sa.Column("project_id", sa.String(36), sa.ForeignKey("security_projects.id"), nullable=False), sa.Column("role", sa.String(64), nullable=False), sa.Column("status", sa.String(16), nullable=False), sa.Column("input_summary", sa.Text(), nullable=False), sa.Column("output_summary", sa.Text(), nullable=False), sa.Column("resource_summary", sa.Text(), nullable=False))
    op.create_index("ix_agent_runs_project_id", "agent_runs", ["project_id"])


def downgrade() -> None:
    op.drop_index("ix_agent_runs_project_id", table_name="agent_runs")
    op.drop_table("agent_runs")
