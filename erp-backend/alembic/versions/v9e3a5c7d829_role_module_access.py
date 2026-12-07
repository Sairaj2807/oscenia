"""role module access

The screens a role may open, editable by the CEO. One row per customised role; a role with no row
uses the shipped set in ``app/core/rbac.py``. Adding the table changes nothing until the CEO saves.

Revision ID: v9e3a5c7d829
Revises: u8d2f4b6c718
Create Date: 2026-12-07 12:30:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = 'v9e3a5c7d829'
down_revision: str | None = 'u8d2f4b6c718'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'role_module_access',
        sa.Column('role', sa.String(length=20), nullable=False),
        sa.Column('modules', postgresql.ARRAY(sa.String(length=40)), nullable=False),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            'updated_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ['updated_by'], ['users.id'], name=op.f('fk_role_module_access_updated_by_users')
        ),
        sa.PrimaryKeyConstraint('role', name=op.f('pk_role_module_access')),
    )


def downgrade() -> None:
    op.drop_table('role_module_access')
