"""DOC-10: Add external_connectors table.

Revision ID: 0004_external_connectors
Revises: 0003_phase4_governance
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0004_external_connectors"
down_revision = "0003_phase4_governance"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "external_connectors",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.String(length=64),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "workspace_id",
            sa.String(length=64),
            sa.ForeignKey("workspaces.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("connector_type", sa.String(length=32), nullable=False),
        sa.Column("config_json", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="active"),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_by", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_connectors_ws",
        "external_connectors",
        ["workspace_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_connectors_ws", table_name="external_connectors")
    op.drop_table("external_connectors")
