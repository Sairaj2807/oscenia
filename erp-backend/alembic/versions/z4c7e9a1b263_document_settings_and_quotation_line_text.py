"""document settings (logo, colours, bank box, contacts, signatures) and quotation line text

* ``document_settings``: one shared row that says how the printed documents look.
* ``quotation_lines.details`` and ``.qty_label``: a sub-description and a quantity as written
  ("1 package", "5 days"). Display only; neither enters a total.

Revision ID: z4c7e9a1b263
Revises: y3b6d8f0a152
Create Date: 2026-12-29 12:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "z4c7e9a1b263"
down_revision: str | None = "y3b6d8f0a152"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("quotation_lines", sa.Column("details", sa.Text(), nullable=True))
    op.add_column("quotation_lines", sa.Column("qty_label", sa.String(length=60), nullable=True))

    op.create_table(
        "document_settings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("logo_data", sa.Text(), nullable=True),
        sa.Column("logo_height", sa.Integer(), server_default="56", nullable=False),
        sa.Column("logo_offset_x", sa.Integer(), server_default="0", nullable=False),
        sa.Column("logo_offset_y", sa.Integer(), server_default="0", nullable=False),
        sa.Column("show_brand_text", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("logo_filter", sa.String(length=16), server_default="original", nullable=False),
        sa.Column("logo_blend", sa.String(length=16), server_default="normal", nullable=False),
        sa.Column("watermark_on", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("watermark_opacity", sa.Integer(), server_default="6", nullable=False),
        sa.Column("primary_color", sa.String(length=7), server_default="#0A1424", nullable=False),
        sa.Column("accent_color", sa.String(length=7), server_default="#C6A15B", nullable=False),
        sa.Column("paper_color", sa.String(length=7), server_default="#FFFFFF", nullable=False),
        sa.Column("letterhead_data", sa.Text(), nullable=True),
        sa.Column("letterhead_opacity", sa.Integer(), server_default="15", nullable=False),
        sa.Column("bank_name", sa.String(length=120), server_default="", nullable=False),
        sa.Column("bank_account_name", sa.String(length=160), server_default="", nullable=False),
        sa.Column("bank_account_no", sa.String(length=64), server_default="", nullable=False),
        sa.Column("contact_whatsapp", sa.String(length=64), server_default="", nullable=False),
        sa.Column("contact_email", sa.String(length=160), server_default="", nullable=False),
        sa.Column("contact_website", sa.String(length=160), server_default="", nullable=False),
        sa.Column("signature_scale", sa.Integer(), server_default="115", nullable=False),
        sa.Column(
            "signatories",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default="[]",
            nullable=False,
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.CheckConstraint("id = 1", name="ck_document_settings_single_row"),
    )


def downgrade() -> None:
    op.drop_table("document_settings")
    op.drop_column("quotation_lines", "qty_label")
    op.drop_column("quotation_lines", "details")
