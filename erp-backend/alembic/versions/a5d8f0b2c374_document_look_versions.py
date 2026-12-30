"""freeze the document look onto issued quotations and invoices

``document_look_versions`` keeps each distinct look once; ``quotations.doc_look_id`` (set when a
quotation is sent) and ``invoices.doc_look_id`` (set when an invoice is raised) point at it, so a
later change to the logo, bank box or signatures does not rewrite documents already issued.

Everything issued *before* this migration is pointed at the look in force now, so that the first
change made after the release does not alter them either.

Revision ID: a5d8f0b2c374
Revises: z4c7e9a1b263
Create Date: 2026-12-30 23:30:00.000000
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "a5d8f0b2c374"
down_revision: str | None = "z4c7e9a1b263"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Kept in step with app/domain/masters/document_look.py (copied, not imported: a migration must
# keep working when the application code moves on).
LOOK_FIELDS = (
    "logo_data", "logo_height", "logo_offset_x", "logo_offset_y", "show_brand_text",
    "logo_filter", "logo_blend", "watermark_on", "watermark_opacity",
    "primary_color", "accent_color", "paper_color", "letterhead_data", "letterhead_opacity",
    "bank_name", "bank_account_name", "bank_account_no",
    "contact_whatsapp", "contact_email", "contact_website",
    "signature_scale", "signatories",
)
DEFAULT_LOOK = {
    "logo_data": None, "logo_height": 56, "logo_offset_x": 0, "logo_offset_y": 0,
    "show_brand_text": True, "logo_filter": "original", "logo_blend": "normal",
    "watermark_on": True, "watermark_opacity": 6,
    "primary_color": "#0A1424", "accent_color": "#C6A15B", "paper_color": "#FFFFFF",
    "letterhead_data": None, "letterhead_opacity": 15,
    "bank_name": "", "bank_account_name": "", "bank_account_no": "",
    "contact_whatsapp": "", "contact_email": "", "contact_website": "",
    "signature_scale": 115, "signatories": [],
}


def upgrade() -> None:
    op.create_table(
        "document_look_versions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("digest", sa.String(length=64), nullable=False, unique=True),
        sa.Column("data", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
    )
    op.add_column("quotations", sa.Column("doc_look_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_quotations_doc_look", "quotations", "document_look_versions", ["doc_look_id"], ["id"]
    )
    op.add_column("invoices", sa.Column("doc_look_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_invoices_doc_look", "invoices", "document_look_versions", ["doc_look_id"], ["id"]
    )

    # Freeze what is already out there at the look in force today.
    bind = op.get_bind()
    row = bind.execute(sa.text("SELECT * FROM document_settings WHERE id = 1")).mappings().first()
    data = {k: row[k] for k in LOOK_FIELDS} if row else dict(DEFAULT_LOOK)
    digest = hashlib.sha256(
        json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    version_id = bind.execute(
        sa.text(
            "INSERT INTO document_look_versions (digest, data) VALUES (:d, CAST(:j AS jsonb)) RETURNING id"
        ),
        {"d": digest, "j": json.dumps(data)},
    ).scalar_one()
    bind.execute(
        sa.text("UPDATE quotations SET doc_look_id = :v WHERE status::text <> 'Draft'"),
        {"v": version_id},
    )
    bind.execute(
        sa.text("UPDATE invoices SET doc_look_id = :v WHERE status::text <> 'Scheduled'"),
        {"v": version_id},
    )


def downgrade() -> None:
    op.drop_constraint("fk_invoices_doc_look", "invoices", type_="foreignkey")
    op.drop_column("invoices", "doc_look_id")
    op.drop_constraint("fk_quotations_doc_look", "quotations", type_="foreignkey")
    op.drop_column("quotations", "doc_look_id")
    op.drop_table("document_look_versions")
