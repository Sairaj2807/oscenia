"""sender name and address on the document look; billing address on clients

``document_settings.company_name`` / ``company_address`` are printed as FROM on every document;
``clients.address`` is printed as BILL TO. All optional, so nothing already issued changes.

Revision ID: c7f0b2d4e596
Revises: b6e9a1c3d485
Create Date: 2026-12-31 09:30:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "c7f0b2d4e596"
down_revision: str | None = "b6e9a1c3d485"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "document_settings",
        sa.Column(
            "company_name", sa.String(160), nullable=False,
            server_default="PT Oscenia Kreasi Prima",
        ),
    )
    op.add_column(
        "document_settings",
        sa.Column("company_address", sa.Text(), nullable=False, server_default=""),
    )
    op.add_column("clients", sa.Column("address", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("clients", "address")
    op.drop_column("document_settings", "company_address")
    op.drop_column("document_settings", "company_name")
