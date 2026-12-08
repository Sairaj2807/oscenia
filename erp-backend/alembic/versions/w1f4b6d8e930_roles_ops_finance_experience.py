"""roles: merge Warehouse into Operation & Finance, add Experience Design & Editing

The ``warehouse`` role is retired: its people become ``finance`` (labelled Operation & Finance),
which now also holds the warehouse screens and stock actions. A new ``experience`` role is added.
Postgres cannot drop an enum value, so ``warehouse`` stays in the type but nothing uses it.

Revision ID: w1f4b6d8e930
Revises: v9e3a5c7d829
Create Date: 2026-12-08 10:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = 'w1f4b6d8e930'
down_revision: str | None = 'v9e3a5c7d829'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # The new value must be committed before anything uses it.
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE user_role ADD VALUE IF NOT EXISTS 'experience'")

    op.execute("UPDATE users SET role = 'finance' WHERE role = 'warehouse'")

    # A CEO-customised Finance screen list keeps working and gains the warehouse screens it now
    # owns; a customised Warehouse list is folded into it. A role with no row uses the shipped set.
    op.execute(
        """
        UPDATE role_module_access f
        SET modules = ARRAY(
            SELECT DISTINCT m FROM unnest(
                f.modules || ARRAY['warehouse']
                || COALESCE((SELECT w.modules FROM role_module_access w WHERE w.role = 'warehouse'), '{}')
            ) AS m ORDER BY m
        )
        WHERE f.role = 'finance'
        """
    )
    op.execute("DELETE FROM role_module_access WHERE role = 'warehouse'")


def downgrade() -> None:
    # Users moved from Warehouse to Finance cannot be told apart again; the enum values stay.
    pass
