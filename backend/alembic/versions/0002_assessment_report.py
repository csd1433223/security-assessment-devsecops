"""添加可追溯 HTML 报告元数据。"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0002_assessment_report"
down_revision: str | None = "0001_security_assessment_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table("assessment_reports", sa.Column("id", sa.String(36), primary_key=True), sa.Column("project_id", sa.String(36), sa.ForeignKey("security_projects.id"), nullable=False), sa.Column("format", sa.String(16), nullable=False), sa.Column("content", sa.Text(), nullable=False), sa.Column("generated_at", sa.DateTime(), nullable=False), sa.UniqueConstraint("project_id"))
    op.create_index("ix_assessment_reports_project_id", "assessment_reports", ["project_id"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_assessment_reports_project_id", table_name="assessment_reports")
    op.drop_table("assessment_reports")
