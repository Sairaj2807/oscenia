"""How the company's printed documents look (logo, colours, bank box, contacts, signatures).

One shared row, read by every screen that prints a PDF and edited by the roles holding the
``edit_document_settings`` action. The PDFs are drawn in the browser, so this only stores the
choices; what it must get right is *what it will accept*: pictures are small ``data:`` URLs of a
known type and size, colours are ``#RRGGBB``, and the lists are bounded.
"""

from __future__ import annotations

import base64
import re
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import CurrentUser, require_action
from app.core.errors import NotFound
from app.core.schemas import Schema
from app.db.session import SessionDep
from app.domain.masters.document_look import DEFAULT_LOOK, look_of
from app.domain.masters.models import DocumentLookVersion, DocumentSettings, User

router = APIRouter(prefix="/document-settings", tags=["document settings"])

EditsDocumentSettings = Annotated[User, Depends(require_action("edit_document_settings"))]

#: The logo and letterhead are resized in the browser before they are sent; this is the ceiling
#: for what the server keeps (characters of the base64 ``data:`` URL, about 750 KB of image).
MAX_IMAGE_CHARS = 1_000_000
#: A drawn or uploaded signature is smaller still.
MAX_SIGNATURE_CHARS = 300_000
MAX_SIGNATORIES = 6

_DATA_URL = re.compile(r"^data:image/(png|jpeg|webp);base64,([A-Za-z0-9+/]+={0,2})$")
_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")
#: First bytes of each accepted type: a base64 string alone proves nothing about the picture.
_MAGIC = {"png": b"\x89PNG\r\n\x1a\n", "jpeg": b"\xff\xd8\xff", "webp": b"RIFF"}


def _check_image(value: str | None, *, limit: int) -> str | None:
    if value is None or value == "":
        return None
    if len(value) > limit:
        raise ValueError("That picture is too large. Use a smaller image.")
    match = _DATA_URL.match(value)
    if match is None:
        raise ValueError("Use a PNG, JPEG or WebP picture.")
    kind, payload = match.groups()
    try:
        head = base64.b64decode(payload[:64] + "=" * (-len(payload[:64]) % 4))[:12]
    except ValueError as exc:
        raise ValueError("That picture could not be read.") from exc
    if not head.startswith(_MAGIC[kind]):
        raise ValueError("The file is not the kind of picture it says it is.")
    return value


def _check_color(value: str) -> str:
    if not _COLOR.match(value):
        raise ValueError("A colour looks like #0A1424.")
    return value.upper()


class Signatory(BaseModel):
    id: str = Field(min_length=1, max_length=40)
    #: The line above the signature: "Authorized Signature", "Approved by"…
    label: str = Field(default="", max_length=80)
    name: str = Field(default="", max_length=120)
    title: str = Field(default="", max_length=120)
    signature: str | None = None
    #: Off means saved but not printed.
    enabled: bool = True

    @field_validator("signature")
    @classmethod
    def _signature(cls, v: str | None) -> str | None:
        return _check_image(v, limit=MAX_SIGNATURE_CHARS)


class DocumentSettingsOut(Schema):
    logo_data: str | None
    logo_height: int
    logo_offset_x: int
    logo_offset_y: int
    show_brand_text: bool
    logo_filter: str
    logo_blend: str
    watermark_on: bool
    watermark_opacity: int
    primary_color: str
    accent_color: str
    paper_color: str
    letterhead_data: str | None
    letterhead_opacity: int
    company_name: str
    company_address: str
    bank_name: str
    bank_account_name: str
    bank_account_no: str
    contact_whatsapp: str
    contact_email: str
    contact_website: str
    signature_scale: int
    signatories: list[Signatory]


class DocumentSettingsUpdate(BaseModel):
    """Every field optional: the screen sends what changed. An empty string clears a picture."""

    logo_data: str | None = None
    logo_height: int | None = Field(default=None, ge=20, le=200)
    logo_offset_x: int | None = Field(default=None, ge=-60, le=80)
    logo_offset_y: int | None = Field(default=None, ge=-40, le=40)
    show_brand_text: bool | None = None
    logo_filter: Literal["original", "gold", "contrast", "white"] | None = None
    logo_blend: Literal["normal", "remove_dark", "remove_white"] | None = None
    watermark_on: bool | None = None
    watermark_opacity: int | None = Field(default=None, ge=0, le=20)
    primary_color: str | None = None
    accent_color: str | None = None
    paper_color: str | None = None
    letterhead_data: str | None = None
    letterhead_opacity: int | None = Field(default=None, ge=3, le=100)
    company_name: str | None = Field(default=None, max_length=160)
    company_address: str | None = Field(default=None, max_length=1000)
    bank_name: str | None = Field(default=None, max_length=120)
    bank_account_name: str | None = Field(default=None, max_length=160)
    bank_account_no: str | None = Field(default=None, max_length=64)
    contact_whatsapp: str | None = Field(default=None, max_length=64)
    contact_email: str | None = Field(default=None, max_length=160)
    contact_website: str | None = Field(default=None, max_length=160)
    signature_scale: int | None = Field(default=None, ge=80, le=160)
    signatories: list[Signatory] | None = Field(default=None, max_length=MAX_SIGNATORIES)

    @field_validator("logo_data", "letterhead_data")
    @classmethod
    def _picture(cls, v: str | None) -> str | None:
        # Kept as "" (not None) so "clear it" survives `exclude_unset`.
        return "" if v == "" else _check_image(v, limit=MAX_IMAGE_CHARS)

    @field_validator("primary_color", "accent_color", "paper_color")
    @classmethod
    def _colors(cls, v: str | None) -> str | None:
        return None if v is None else _check_color(v)

    @field_validator("signatories")
    @classmethod
    def _unique_ids(cls, v: list[Signatory] | None) -> list[Signatory] | None:
        if v is not None and len({s.id for s in v}) != len(v):
            raise ValueError("Each signatory needs its own id.")
        return v


async def get_document_settings(session: AsyncSession) -> DocumentSettings:
    """The one row, created on first use with the defaults."""
    row = await session.get(DocumentSettings, 1)
    if row is None:
        row = DocumentSettings(
            id=1,
            logo_height=56,
            logo_offset_x=0,
            logo_offset_y=0,
            show_brand_text=True,
            logo_filter="original",
            logo_blend="normal",
            watermark_on=True,
            watermark_opacity=6,
            primary_color="#0A1424",
            accent_color="#C6A15B",
            paper_color="#FFFFFF",
            letterhead_opacity=15,
            company_name="PT Oscenia Kreasi Prima",
            company_address="",
            bank_name="",
            bank_account_name="",
            bank_account_no="",
            contact_whatsapp="",
            contact_email="",
            contact_website="",
            signature_scale=115,
            signatories=[],
        )
        session.add(row)
        await session.flush()
    return row


@router.get("", response_model=DocumentSettingsOut)
async def read_document_settings(session: SessionDep, user: CurrentUser) -> DocumentSettingsOut:
    """Read by every screen that prints a PDF, so any login with a business module may call it."""
    return DocumentSettingsOut.model_validate(await get_document_settings(session))


@router.get("/versions/{version_id}", response_model=DocumentSettingsOut)
async def read_document_look_version(
    session: SessionDep, user: CurrentUser, version_id: int
) -> DocumentSettingsOut:
    """The look a document was issued with. Read-only: versions are never edited."""
    version = await session.get(DocumentLookVersion, version_id)
    if version is None:
        raise NotFound("That document look does not exist.")
    # A setting added after this look was frozen is not in it: take today's value for that one only.
    current = look_of(await session.get(DocumentSettings, 1))
    return DocumentSettingsOut.model_validate({**DEFAULT_LOOK, **current, **version.data})


@router.patch("", response_model=DocumentSettingsOut)
async def update_document_settings(
    session: SessionDep, user: EditsDocumentSettings, body: DocumentSettingsUpdate
) -> DocumentSettingsOut:
    row = await get_document_settings(session)
    for field, value in body.model_dump(exclude_unset=True).items():
        if field in {"logo_data", "letterhead_data"}:
            value = value or None
        # `None` means "not sent" for the plain fields; an explicit null would wipe a NOT NULL one.
        elif value is None:
            continue
        setattr(row, field, value)
    await session.flush()
    return DocumentSettingsOut.model_validate(row)
