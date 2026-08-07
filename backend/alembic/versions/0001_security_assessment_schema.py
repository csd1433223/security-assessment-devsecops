"""创建受控安全评估核心事实表。"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0001_security_assessment_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table("security_projects", sa.Column("id", sa.String(36), primary_key=True), sa.Column("source_type", sa.String(32), nullable=False), sa.Column("source_ref", sa.String(160), nullable=False), sa.Column("fingerprint", sa.String(64), nullable=False), sa.Column("status", sa.String(16), nullable=False), sa.Column("created_at", sa.DateTime(), nullable=False))
    op.create_table("assessment_stages", sa.Column("id", sa.String(36), primary_key=True), sa.Column("project_id", sa.String(36), sa.ForeignKey("security_projects.id"), nullable=False), sa.Column("name", sa.String(32), nullable=False), sa.Column("status", sa.String(16), nullable=False), sa.UniqueConstraint("project_id", "name", name="uq_stage_project_name"))
    op.create_index("ix_assessment_stages_project_id", "assessment_stages", ["project_id"])
    op.create_table("assessment_events", sa.Column("id", sa.String(36), primary_key=True), sa.Column("project_id", sa.String(36), sa.ForeignKey("security_projects.id"), nullable=False), sa.Column("seq", sa.Integer(), nullable=False), sa.Column("type", sa.String(64), nullable=False), sa.Column("payload", sa.JSON(), nullable=False), sa.Column("occurred_at", sa.DateTime(), nullable=False), sa.UniqueConstraint("project_id", "seq", name="uq_event_project_seq"))
    op.create_index("ix_assessment_events_project_id", "assessment_events", ["project_id"])
    op.create_table("findings", sa.Column("id", sa.String(36), primary_key=True), sa.Column("project_id", sa.String(36), sa.ForeignKey("security_projects.id"), nullable=False), sa.Column("status", sa.String(24), nullable=False), sa.Column("severity", sa.String(16), nullable=False), sa.Column("location", sa.String(256), nullable=False), sa.Column("evidence", sa.Text(), nullable=False), sa.Column("recommendation", sa.Text(), nullable=False))
    op.create_index("ix_findings_project_id", "findings", ["project_id"])


def downgrade() -> None:
    op.drop_index("ix_findings_project_id", table_name="findings"); op.drop_table("findings")
    op.drop_index("ix_assessment_events_project_id", table_name="assessment_events"); op.drop_table("assessment_events")
    op.drop_index("ix_assessment_stages_project_id", table_name="assessment_stages"); op.drop_table("assessment_stages")
    op.drop_table("security_projects")
