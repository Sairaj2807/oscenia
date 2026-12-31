"""Freezing the document look onto a document when it is issued.

``stamp_version`` returns the id of the look the company has *right now*, creating its version row
the first time that exact look is seen. Quotations take it when sent, invoices when raised; a
document's PDF is later drawn from that version, not from whatever the settings have become.
"""

from __future__ import annotations

import hashlib
import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.masters.models import DocumentLookVersion, DocumentSettings

#: Every setting that changes how a page looks. ``updated_at`` is left out on purpose: saving the
#: same look again must not mint a new version.
LOOK_FIELDS: tuple[str, ...] = (
    "logo_data", "logo_height", "logo_offset_x", "logo_offset_y", "show_brand_text",
    "logo_filter", "logo_blend", "watermark_on", "watermark_opacity",
    "primary_color", "accent_color", "paper_color", "letterhead_data", "letterhead_opacity",
    "company_name", "company_address",
    "bank_name", "bank_account_name", "bank_account_no",
    "contact_whatsapp", "contact_email", "contact_website",
    "signature_scale", "signatories",
)

DEFAULT_LOOK: dict = {
    "logo_data": None, "logo_height": 56, "logo_offset_x": 0, "logo_offset_y": 0,
    "show_brand_text": True, "logo_filter": "original", "logo_blend": "normal",
    "watermark_on": True, "watermark_opacity": 6,
    "primary_color": "#0A1424", "accent_color": "#C6A15B", "paper_color": "#FFFFFF",
    "letterhead_data": None, "letterhead_opacity": 15,
    "company_name": "PT Oscenia Kreasi Prima", "company_address": "",
    "bank_name": "", "bank_account_name": "", "bank_account_no": "",
    "contact_whatsapp": "", "contact_email": "", "contact_website": "",
    "signature_scale": 115, "signatories": [],
}


def look_of(row: DocumentSettings | None) -> dict:
    if row is None:
        return dict(DEFAULT_LOOK)
    return {name: getattr(row, name) for name in LOOK_FIELDS}


async def stamp_version(session: AsyncSession) -> int:
    """The id of the current look's version row, created if this exact look is new."""
    row = await session.get(DocumentSettings, 1)
    data = look_of(row)
    digest = hashlib.sha256(
        json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    existing = (
        await session.execute(
            select(DocumentLookVersion.id).where(DocumentLookVersion.digest == digest)
        )
    ).scalar_one_or_none()
    if existing is not None:
        return existing
    version = DocumentLookVersion(digest=digest, data=data)
    session.add(version)
    await session.flush()
    return version.id
