"""为安全评估项目加入演示用户所有权。"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003_project_owner"
down_revision: str | None = "0002_assessment_report"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("security_projects", sa.Column("owner_id", sa.String(80), nullable=False, server_default="anonymous"))
    op.create_index("ix_security_projects_owner_id", "security_projects", ["owner_id"])


def downgrade() -> None:
    op.drop_index("ix_security_projects_owner_id", table_name="security_projects")
    op.drop_column("security_projects", "owner_id")
