"""记录受控源码清单摘要。"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0004_source_manifest"
down_revision: str | None = "0003_project_owner"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table("source_manifests", sa.Column("id", sa.String(36), primary_key=True), sa.Column("project_id", sa.String(36), sa.ForeignKey("security_projects.id"), nullable=False), sa.Column("file_count", sa.Integer(), nullable=False), sa.Column("size_bytes", sa.Integer(), nullable=False), sa.Column("fingerprint", sa.String(64), nullable=False), sa.Column("validation_status", sa.String(24), nullable=False), sa.UniqueConstraint("project_id"))
    op.create_index("ix_source_manifests_project_id", "source_manifests", ["project_id"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_source_manifests_project_id", table_name="source_manifests")
    op.drop_table("source_manifests")
