"""The website's portfolio: a public read API for the site, and the admin API that edits it.

Two routers, kept apart: ``public_router`` (no login, only published projects, only fields the page
shows) and ``admin_router`` (``/site-admin``, a website-admin cookie, never an ERP token).
"""

from __future__ import annotations

import logging
import re
import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, File, Request, Response, UploadFile, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.errors import Conflict, Invalid, NotFound, TooManyAttempts
from app.core.schemas import Schema
from app.core.security import AuthError, hash_password, verify_password
from app.core.storage import SITE_IMAGE, SITE_LOGO, SITE_VIDEO, get_storage
from app.core.throttle import Throttle
from app.db.session import SessionDep
from app.domain.audit.service import record_audit
from app.domain.events.public import client_ip, hit
from app.domain.site import mail
from app.domain.site.auth import (
    CurrentSiteAdmin,
    clear_cookie,
    issue_token,
    set_cookie,
    site_login_throttle,
    throttle_keys,
)
from app.domain.site.models import (
    ClientLogo,
    Inquiry,
    PortfolioImage,
    PortfolioProject,
    SiteAdmin,
    Testimonial,
)

KEY_SHAPE = re.compile(r"^[0-9a-f]{2}/[0-9a-f]{2}/[0-9a-f]{64}\.[a-z0-9]{1,8}$")
SLUG_SHAPE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
#: Photographs shipped with the site itself (the six starting tiles).
LEGACY_PREFIX = "/services/"
MEDIA_URL = "/api/v1/site/media/"
EVENT_TYPES = 4  # contact.eventTypes on the site: the four event categories
MAX_GALLERY = 24

# One hash to check against when the address is unknown, so a missing account takes as long to
# refuse as a wrong password does.
_DUMMY_HASH = hash_password("not-a-real-password")


def media_url(ref: str | None) -> str | None:
    if not ref:
        return None
    return ref if ref.startswith("/") else MEDIA_URL + ref


# ---------------------------------------------------------------------------
# Public: what the website reads
# ---------------------------------------------------------------------------

public_router = APIRouter(prefix="/site", tags=["site"])

_PUBLIC_CACHE = "public, max-age=20"


class TileOut(Schema):
    slug: str
    client: str
    event_type: int
    logo_url: str | None
    tile_url: str
    video_url: str | None


class Bilingual(Schema):
    en: str
    id: str


class CaseOut(TileOut):
    hero_url: str
    intro: Bilingual
    body: Bilingual
    gallery: list[str]


def _tile(p: PortfolioProject) -> dict[str, Any]:
    return {
        "slug": p.slug,
        "client": p.client,
        "event_type": p.event_type,
        "logo_url": media_url(p.logo_key),
        "tile_url": media_url(p.tile_key),
        "video_url": media_url(p.video_key),
    }


async def _gallery(session: AsyncSession, project_id: uuid.UUID) -> list[str]:
    rows = await session.execute(
        select(PortfolioImage.storage_key)
        .where(PortfolioImage.project_id == project_id)
        .order_by(PortfolioImage.position)
    )
    return [media_url(k) or "" for (k,) in rows.all()]


@public_router.get("/portfolio", response_model=list[TileOut])
async def public_list(session: SessionDep, response: Response) -> list[dict[str, Any]]:
    response.headers["Cache-Control"] = _PUBLIC_CACHE
    rows = await session.execute(
        select(PortfolioProject)
        .where(PortfolioProject.published.is_(True))
        .order_by(PortfolioProject.position, PortfolioProject.created_at)
    )
    return [_tile(p) for p in rows.scalars()]


@public_router.get("/portfolio/{slug}", response_model=CaseOut)
async def public_case(session: SessionDep, response: Response, slug: str) -> dict[str, Any]:
    response.headers["Cache-Control"] = _PUBLIC_CACHE
    project = (
        await session.execute(
            select(PortfolioProject).where(
                PortfolioProject.slug == slug, PortfolioProject.published.is_(True)
            )
        )
    ).scalar_one_or_none()
    if project is None:
        raise NotFound("No such project.")
    return {
        **_tile(project),
        "hero_url": media_url(project.hero_key or project.tile_key),
        "intro": {"en": project.intro_en, "id": project.intro_id},
        "body": {"en": project.body_en, "id": project.body_id},
        "gallery": await _gallery(session, project.id),
    }


class LogoOut(Schema):
    name: str
    logo_url: str


@public_router.get("/logos", response_model=list[LogoOut])
async def public_logos(session: SessionDep, response: Response) -> list[dict[str, Any]]:
    response.headers["Cache-Control"] = _PUBLIC_CACHE
    rows = await session.execute(
        select(ClientLogo)
        .where(ClientLogo.published.is_(True))
        .order_by(ClientLogo.position, ClientLogo.created_at)
    )
    return [{"name": r.name, "logo_url": media_url(r.logo_key)} for r in rows.scalars()]


class TestimonialOut(Schema):
    quote: Bilingual
    author: str


@public_router.get("/testimonials", response_model=list[TestimonialOut])
async def public_testimonials(session: SessionDep, response: Response) -> list[dict[str, Any]]:
    response.headers["Cache-Control"] = _PUBLIC_CACHE
    rows = await session.execute(
        select(Testimonial)
        .where(Testimonial.published.is_(True))
        .order_by(Testimonial.position, Testimonial.created_at)
    )
    return [
        {"quote": {"en": r.quote_en, "id": r.quote_id or r.quote_en}, "author": r.author}
        for r in rows.scalars()
    ]


#: Five inquiries an hour per caller: a real person sends one, a script sends hundreds.
inquiry_throttle = Throttle("site-inquiry", limit=5, window_seconds=3600, block_seconds=3600)


class InquiryIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=3, max_length=254)
    company: str = Field(default="", max_length=120)
    phone: str = Field(default="", max_length=60)
    event_type: str = Field(default="", max_length=80)
    guests: str = Field(default="", max_length=20)
    event_date: str = Field(default="", max_length=20)
    details: str = Field(default="", max_length=4000)
    #: A hidden field a person never fills in; a form-filling script does.
    website: str = Field(default="", max_length=200)

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        v = v.strip()
        if not re.fullmatch(r"[^@\s<>,;]+@[^@\s<>,;]+\.[^@\s<>,;]+", v):
            raise ValueError("Enter a valid email address.")
        return v


class InquiryOut(Schema):
    ok: bool


@public_router.post("/inquiry", response_model=InquiryOut, status_code=201)
async def send_inquiry(
    request: Request, session: SessionDep, body: InquiryIn
) -> dict[str, bool]:
    """Save the Start Your Event form, then email it to the team. The form is kept even if the
    email cannot be sent, so no inquiry is lost."""
    if body.website:  # the honeypot: pretend it worked
        return {"ok": True}
    await hit(session, inquiry_throttle, request)
    row = Inquiry(
        name=body.name.strip(), email=body.email, company=body.company.strip(),
        phone=body.phone.strip(), event_type=body.event_type.strip(), guests=body.guests.strip(),
        event_date=body.event_date.strip(), details=body.details.strip(),
    )  # fmt: skip
    session.add(row)
    await session.flush()
    if mail.configured():
        text = "\n".join(
            [
                f"Name: {row.name}",
                f"Email: {row.email}",
                f"Company: {row.company}",
                f"Phone: {row.phone}",
                f"Event type: {row.event_type}",
                f"Guests: {row.guests}",
                f"Date: {row.event_date}",
                "",
                row.details,
                "",
                f"Sent from the website form (caller {client_ip(request)}).",
            ]
        )
        try:
            await run_in_threadpool(
                mail.send_inquiry,
                subject=f"New event inquiry — {row.name}",
                body=text,
                reply_to=row.email,
            )
            row.emailed = True
        except Exception:  # noqa: BLE001 - the form is saved; the team can read it in the database
            logging.getLogger(__name__).exception("Inquiry %s was saved but not emailed", row.id)
    return {"ok": True}


async def _is_site_key(session: AsyncSession, key: str) -> bool:
    for column in (
        PortfolioProject.logo_key,
        PortfolioProject.tile_key,
        PortfolioProject.hero_key,
        PortfolioProject.video_key,
        PortfolioImage.storage_key,
        ClientLogo.logo_key,
    ):
        if (await session.execute(select(column).where(column == key).limit(1))).first():
            return True
    return False


@public_router.get("/media/{storage_key:path}")
async def public_media(session: SessionDep, storage_key: str) -> Response:
    """A website image. Only keys a portfolio row names are served: the store also holds finance
    attachments, and a key must never open one of those."""
    if not KEY_SHAPE.match(storage_key) or not await _is_site_key(session, storage_key):
        raise NotFound("No such image.")
    return get_storage().serve(storage_key, public=True)


# ---------------------------------------------------------------------------
# Admin: sign in
# ---------------------------------------------------------------------------

admin_router = APIRouter(prefix="/site-admin", tags=["site-admin"])


class LoginIn(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=200)


class AdminOut(Schema):
    email: str
    full_name: str


class PasswordIn(BaseModel):
    current: str = Field(max_length=200)
    new: str = Field(min_length=12, max_length=200)


def _norm(email: str) -> str:
    return email.strip().lower()


@admin_router.post("/login", response_model=AdminOut)
async def login(
    request: Request, response: Response, session: SessionDep, body: LoginIn
) -> SiteAdmin:
    """Every failure says the same thing: unknown address, wrong password and a switched-off
    account are not told apart. Attempts are counted, and committed, before the password is
    checked."""
    keys = throttle_keys(request, body.email)
    verdict = await site_login_throttle.attempt(session, keys)
    await session.commit()
    if not verdict.allowed:
        raise TooManyAttempts(
            "Too many failed sign-in attempts. Try again shortly.",
            retry_after=verdict.retry_after,
        )

    admin = (
        await session.execute(select(SiteAdmin).where(SiteAdmin.email == _norm(body.email)))
    ).scalar_one_or_none()
    ok = verify_password(body.password, admin.password_hash if admin else _DUMMY_HASH)
    if admin is None or not ok or not admin.active:
        raise AuthError("Those credentials are not valid.")

    await site_login_throttle.clear(session, keys)
    admin.last_login_at = datetime.now(UTC)
    set_cookie(response, issue_token(admin))
    return admin


@admin_router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(response: Response) -> None:
    clear_cookie(response)


@admin_router.get("/me", response_model=AdminOut)
async def me(admin: CurrentSiteAdmin) -> SiteAdmin:
    return admin


@admin_router.post("/password", response_model=AdminOut)
async def change_password(
    request: Request, response: Response, session: SessionDep, admin: CurrentSiteAdmin,
    body: PasswordIn,
) -> SiteAdmin:  # fmt: skip
    keys = [f"admin:{admin.id}"]
    verdict = await site_login_throttle.attempt(session, keys)
    await session.commit()
    if not verdict.allowed:
        raise TooManyAttempts(
            "Too many attempts. Try again shortly.", retry_after=verdict.retry_after
        )
    if not verify_password(body.current, admin.password_hash):
        raise AuthError("That is not your current password.")
    if body.new == body.current:
        raise Invalid("Choose a password you have not used.")
    await site_login_throttle.clear(session, keys)
    admin.password_hash = hash_password(body.new)
    admin.token_version += 1  # every other session ends
    set_cookie(response, issue_token(admin))
    await record_audit(
        session, actor_label=f"site admin {admin.email}", action="site_admin.password",
        entity_type="site_admin", entity_id=admin.id, request=request,
    )  # fmt: skip
    return admin


# ---------------------------------------------------------------------------
# Admin: projects
# ---------------------------------------------------------------------------


class ProjectIn(BaseModel):
    slug: str = Field(min_length=1, max_length=60)
    client: str = Field(min_length=1, max_length=80)
    event_type: int = Field(ge=0, lt=EVENT_TYPES)
    logo_key: str | None = None
    tile_key: str
    hero_key: str | None = None
    video_key: str | None = None
    intro_en: str = Field(max_length=400)
    body_en: str = Field(max_length=4000)
    intro_id: str = Field(max_length=400)
    body_id: str = Field(max_length=4000)
    published: bool = True
    gallery: list[str] = Field(default_factory=list, max_length=MAX_GALLERY)

    @field_validator("client", "intro_en", "body_en", "intro_id", "body_id")
    @classmethod
    def _text(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("This cannot be blank.")
        return v

    @field_validator("slug")
    @classmethod
    def _slug(cls, v: str) -> str:
        v = v.strip().lower()
        if not SLUG_SHAPE.match(v):
            raise ValueError("Use lower-case letters, numbers and single hyphens.")
        return v


class ProjectAdminOut(Schema):
    id: uuid.UUID
    slug: str
    client: str
    event_type: int
    logo_key: str | None
    logo_url: str | None
    tile_key: str
    tile_url: str
    hero_key: str | None
    hero_url: str | None
    video_key: str | None
    video_url: str | None
    intro_en: str
    body_en: str
    intro_id: str
    body_id: str
    published: bool
    position: int
    gallery: list[dict[str, str]]


class ReorderIn(BaseModel):
    ids: list[uuid.UUID]


class UploadOut(Schema):
    key: str
    url: str


async def _out(session: AsyncSession, p: PortfolioProject) -> dict[str, Any]:
    rows = await session.execute(
        select(PortfolioImage.storage_key)
        .where(PortfolioImage.project_id == p.id)
        .order_by(PortfolioImage.position)
    )
    return {
        "id": p.id, "slug": p.slug, "client": p.client, "event_type": p.event_type,
        "logo_key": p.logo_key, "logo_url": media_url(p.logo_key),
        "tile_key": p.tile_key, "tile_url": media_url(p.tile_key),
        "hero_key": p.hero_key, "hero_url": media_url(p.hero_key),
        "video_key": p.video_key, "video_url": media_url(p.video_key),
        "intro_en": p.intro_en, "body_en": p.body_en, "intro_id": p.intro_id, "body_id": p.body_id,
        "published": p.published, "position": p.position,
        "gallery": [{"key": k, "url": media_url(k) or ""} for (k,) in rows.all()],
    }  # fmt: skip


def _check_ref(ref: str | None, *, what: str) -> None:
    """A starting photograph shipped with the site, or a file this store really holds."""
    if ref is None:
        return
    if ref.startswith("/"):
        if not (ref.startswith(LEGACY_PREFIX) and ref.endswith(".webp") and ".." not in ref):
            raise Invalid(f"{what}: that is not an image on this site.")
        return
    if not KEY_SHAPE.match(ref):
        raise Invalid(f"{what}: that is not an uploaded image.")
    try:
        get_storage().open(ref).close()
    except Exception as exc:  # noqa: BLE001 - any failure to open means it is not there
        raise Invalid(f"{what}: that image is not in the store. Upload it again.") from exc


def _check_video(ref: str | None) -> None:
    if ref is None:
        return
    if not KEY_SHAPE.match(ref) or not ref.endswith((".mp4", ".webm")):
        raise Invalid("Video: that is not an uploaded video.")
    try:
        get_storage().open(ref).close()
    except Exception as exc:  # noqa: BLE001
        raise Invalid("Video: that video is not in the store. Upload it again.") from exc


def _check_project(body: ProjectIn) -> None:
    _check_ref(body.logo_key, what="Logo")
    _check_ref(body.tile_key, what="Tile image")
    _check_ref(body.hero_key, what="Hero image")
    _check_video(body.video_key)
    for key in body.gallery:
        _check_ref(key, what="Gallery photo")


async def _write_gallery(session: AsyncSession, project_id: uuid.UUID, keys: list[str]) -> None:
    await session.execute(delete(PortfolioImage).where(PortfolioImage.project_id == project_id))
    for i, key in enumerate(keys):
        session.add(PortfolioImage(project_id=project_id, storage_key=key, position=i))


async def _get(session: AsyncSession, project_id: uuid.UUID) -> PortfolioProject:
    project = (
        await session.execute(
            select(PortfolioProject).where(PortfolioProject.id == project_id).with_for_update()
        )
    ).scalar_one_or_none()
    if project is None:
        raise NotFound("No such project.")
    return project


async def _audit(
    session: AsyncSession,
    admin: SiteAdmin,
    request: Request,
    action: str,
    project: PortfolioProject,
    detail: dict[str, Any] | None = None,
) -> None:
    await record_audit(
        session, actor_label=f"site admin {admin.email}", action=action,
        entity_type="portfolio", entity_id=project.id,
        detail={"slug": project.slug, "client": project.client, **(detail or {})}, request=request,
    )  # fmt: skip


@admin_router.get("/projects", response_model=list[ProjectAdminOut])
async def list_projects(session: SessionDep, admin: CurrentSiteAdmin) -> list[dict[str, Any]]:
    rows = await session.execute(
        select(PortfolioProject).order_by(PortfolioProject.position, PortfolioProject.created_at)
    )
    return [await _out(session, p) for p in rows.scalars()]


@admin_router.post("/projects", response_model=ProjectAdminOut, status_code=201)
async def create_project(
    request: Request, session: SessionDep, admin: CurrentSiteAdmin, body: ProjectIn
) -> dict[str, Any]:
    _check_project(body)
    taken = await session.execute(
        select(PortfolioProject.id).where(PortfolioProject.slug == body.slug)
    )
    if taken.first():
        raise Conflict("Another project already uses that address. Choose a different one.")
    top = (
        await session.execute(select(func.coalesce(func.max(PortfolioProject.position), -1)))
    ).scalar_one()
    project = PortfolioProject(
        slug=body.slug, client=body.client, event_type=body.event_type, logo_key=body.logo_key,
        tile_key=body.tile_key, hero_key=body.hero_key, video_key=body.video_key,
        intro_en=body.intro_en,
        body_en=body.body_en, intro_id=body.intro_id, body_id=body.body_id,
        published=body.published, position=top + 1,
    )  # fmt: skip
    session.add(project)
    await session.flush()
    await _write_gallery(session, project.id, body.gallery)
    await _audit(session, admin, request, "portfolio.create", project)
    await session.flush()
    return await _out(session, project)


@admin_router.put("/projects/{project_id}", response_model=ProjectAdminOut)
async def update_project(
    request: Request, session: SessionDep, admin: CurrentSiteAdmin, project_id: uuid.UUID,
    body: ProjectIn,
) -> dict[str, Any]:  # fmt: skip
    _check_project(body)
    project = await _get(session, project_id)
    if body.slug != project.slug:
        # The address is part of every link to the page, so it is chosen once.
        raise Invalid("A project's address cannot change after it is created.")
    changed = [
        f for f in ("client", "event_type", "logo_key", "tile_key", "hero_key", "video_key",
                    "intro_en", "body_en", "intro_id", "body_id", "published")
        if getattr(project, f) != getattr(body, f)
    ]  # fmt: skip
    for field in changed:
        setattr(project, field, getattr(body, field))
    await _write_gallery(session, project.id, body.gallery)
    await _audit(session, admin, request, "portfolio.update", project, {"changed": changed})
    await session.flush()
    return await _out(session, project)


@admin_router.post("/projects/{project_id}/visibility", response_model=ProjectAdminOut)
async def set_visibility(
    request: Request, session: SessionDep, admin: CurrentSiteAdmin, project_id: uuid.UUID,
    published: bool,
) -> dict[str, Any]:  # fmt: skip
    project = await _get(session, project_id)
    project.published = published
    await _audit(
        session, admin, request, "portfolio.publish" if published else "portfolio.hide", project
    )
    await session.flush()
    return await _out(session, project)


@admin_router.delete("/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    request: Request, session: SessionDep, admin: CurrentSiteAdmin, project_id: uuid.UUID
) -> None:
    project = await _get(session, project_id)
    await _audit(session, admin, request, "portfolio.delete", project)
    await session.delete(project)


@admin_router.post("/projects/reorder", response_model=list[ProjectAdminOut])
async def reorder(
    request: Request, session: SessionDep, admin: CurrentSiteAdmin, body: ReorderIn
) -> list[dict[str, Any]]:
    existing = {pid for (pid,) in (await session.execute(select(PortfolioProject.id))).all()}
    if set(body.ids) != existing or len(body.ids) != len(existing):
        raise Invalid("Send every project exactly once.")
    for position, pid in enumerate(body.ids):
        await session.execute(
            update(PortfolioProject).where(PortfolioProject.id == pid).values(position=position)
        )
    await record_audit(
        session, actor_label=f"site admin {admin.email}", action="portfolio.reorder",
        entity_type="portfolio", entity_id="all", detail={"order": [str(i) for i in body.ids]},
        request=request,
    )  # fmt: skip
    rows = await session.execute(
        select(PortfolioProject).order_by(PortfolioProject.position, PortfolioProject.created_at)
    )
    return [await _out(session, p) for p in rows.scalars()]


@admin_router.post("/uploads/{kind}", response_model=UploadOut, status_code=201)
async def upload(
    admin: CurrentSiteAdmin, kind: str, file: Annotated[UploadFile, File()]
) -> dict[str, str]:
    """Store one image (``logo`` or ``image``). The store checks the bytes, strips hidden data
    such as location, and resizes; the key it returns goes into the project when it is saved."""
    spec = {"logo": SITE_LOGO, "image": SITE_IMAGE, "video": SITE_VIDEO}.get(kind)
    if spec is None:
        raise NotFound("Upload a logo, an image or a video.")
    stored = await run_in_threadpool(
        get_storage().save,
        file.file,
        kind=spec,
        content_type=file.content_type or "application/octet-stream",
        filename=file.filename or "image",
    )
    return {"key": stored.storage_key, "url": MEDIA_URL + stored.storage_key}


# ---------------------------------------------------------------------------
# Admin: client logos and testimonials (Home page)
# ---------------------------------------------------------------------------


class LogoIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    logo_key: str
    published: bool = True

    @field_validator("name")
    @classmethod
    def _name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("This cannot be blank.")
        return v


class LogoAdminOut(Schema):
    id: uuid.UUID
    name: str
    logo_key: str
    logo_url: str
    published: bool
    position: int


def _logo_out(r: ClientLogo) -> dict[str, Any]:
    return {
        "id": r.id, "name": r.name, "logo_key": r.logo_key, "logo_url": media_url(r.logo_key),
        "published": r.published, "position": r.position,
    }  # fmt: skip


async def _audit_row(
    session: AsyncSession, admin: SiteAdmin, request: Request, action: str, kind: str,
    entity_id: uuid.UUID | str, detail: dict[str, Any] | None = None,
) -> None:  # fmt: skip
    await record_audit(
        session, actor_label=f"site admin {admin.email}", action=action, entity_type=kind,
        entity_id=entity_id, detail=detail or {}, request=request,
    )  # fmt: skip


@admin_router.get("/logos", response_model=list[LogoAdminOut])
async def list_logos(session: SessionDep, admin: CurrentSiteAdmin) -> list[dict[str, Any]]:
    rows = await session.execute(
        select(ClientLogo).order_by(ClientLogo.position, ClientLogo.created_at)
    )
    return [_logo_out(r) for r in rows.scalars()]


@admin_router.post("/logos", response_model=LogoAdminOut, status_code=201)
async def create_logo(
    request: Request, session: SessionDep, admin: CurrentSiteAdmin, body: LogoIn
) -> dict[str, Any]:
    _check_ref(body.logo_key, what="Logo")
    top = (
        await session.execute(select(func.coalesce(func.max(ClientLogo.position), -1)))
    ).scalar_one()
    row = ClientLogo(
        name=body.name, logo_key=body.logo_key, published=body.published, position=top + 1
    )
    session.add(row)
    await session.flush()
    await _audit_row(session, admin, request, "client_logo.create", "client_logo", row.id,
                     {"name": row.name})  # fmt: skip
    return _logo_out(row)


async def _logo(session: AsyncSession, logo_id: uuid.UUID) -> ClientLogo:
    row = (
        await session.execute(select(ClientLogo).where(ClientLogo.id == logo_id).with_for_update())
    ).scalar_one_or_none()
    if row is None:
        raise NotFound("No such logo.")
    return row


@admin_router.put("/logos/{logo_id}", response_model=LogoAdminOut)
async def update_logo(
    request: Request, session: SessionDep, admin: CurrentSiteAdmin, logo_id: uuid.UUID,
    body: LogoIn,
) -> dict[str, Any]:  # fmt: skip
    _check_ref(body.logo_key, what="Logo")
    row = await _logo(session, logo_id)
    row.name, row.logo_key, row.published = body.name, body.logo_key, body.published
    await _audit_row(session, admin, request, "client_logo.update", "client_logo", row.id,
                     {"name": row.name})  # fmt: skip
    await session.flush()
    return _logo_out(row)


@admin_router.delete("/logos/{logo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_logo(
    request: Request, session: SessionDep, admin: CurrentSiteAdmin, logo_id: uuid.UUID
) -> None:
    row = await _logo(session, logo_id)
    await _audit_row(session, admin, request, "client_logo.delete", "client_logo", row.id,
                     {"name": row.name})  # fmt: skip
    await session.delete(row)


@admin_router.post("/logos/reorder", response_model=list[LogoAdminOut])
async def reorder_logos(
    request: Request, session: SessionDep, admin: CurrentSiteAdmin, body: ReorderIn
) -> list[dict[str, Any]]:
    existing = {i for (i,) in (await session.execute(select(ClientLogo.id))).all()}
    if set(body.ids) != existing or len(body.ids) != len(existing):
        raise Invalid("Send every logo exactly once.")
    for position, lid in enumerate(body.ids):
        await session.execute(
            update(ClientLogo).where(ClientLogo.id == lid).values(position=position)
        )
    await _audit_row(session, admin, request, "client_logo.reorder", "client_logo", "all")
    return await list_logos(session, admin)


class TestimonialIn(BaseModel):
    quote_en: str = Field(min_length=1, max_length=600)
    quote_id: str = Field(default="", max_length=600)
    author: str = Field(min_length=1, max_length=120)
    published: bool = True

    @field_validator("quote_en", "author")
    @classmethod
    def _text(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("This cannot be blank.")
        return v

    @field_validator("quote_id")
    @classmethod
    def _opt(cls, v: str) -> str:
        return v.strip()


class TestimonialAdminOut(Schema):
    id: uuid.UUID
    quote_en: str
    quote_id: str
    author: str
    published: bool
    position: int


def _t_out(r: Testimonial) -> dict[str, Any]:
    return {
        "id": r.id, "quote_en": r.quote_en, "quote_id": r.quote_id, "author": r.author,
        "published": r.published, "position": r.position,
    }  # fmt: skip


async def _testimonial(session: AsyncSession, tid: uuid.UUID) -> Testimonial:
    row = (
        await session.execute(select(Testimonial).where(Testimonial.id == tid).with_for_update())
    ).scalar_one_or_none()
    if row is None:
        raise NotFound("No such testimonial.")
    return row


@admin_router.get("/testimonials", response_model=list[TestimonialAdminOut])
async def list_testimonials(session: SessionDep, admin: CurrentSiteAdmin) -> list[dict[str, Any]]:
    rows = await session.execute(
        select(Testimonial).order_by(Testimonial.position, Testimonial.created_at)
    )
    return [_t_out(r) for r in rows.scalars()]


@admin_router.post("/testimonials", response_model=TestimonialAdminOut, status_code=201)
async def create_testimonial(
    request: Request, session: SessionDep, admin: CurrentSiteAdmin, body: TestimonialIn
) -> dict[str, Any]:
    top = (
        await session.execute(select(func.coalesce(func.max(Testimonial.position), -1)))
    ).scalar_one()
    row = Testimonial(**body.model_dump(), position=top + 1)
    session.add(row)
    await session.flush()
    await _audit_row(session, admin, request, "testimonial.create", "testimonial", row.id,
                     {"author": row.author})  # fmt: skip
    return _t_out(row)


@admin_router.put("/testimonials/{tid}", response_model=TestimonialAdminOut)
async def update_testimonial(
    request: Request, session: SessionDep, admin: CurrentSiteAdmin, tid: uuid.UUID,
    body: TestimonialIn,
) -> dict[str, Any]:  # fmt: skip
    row = await _testimonial(session, tid)
    for field, value in body.model_dump().items():
        setattr(row, field, value)
    await _audit_row(session, admin, request, "testimonial.update", "testimonial", row.id,
                     {"author": row.author})  # fmt: skip
    await session.flush()
    return _t_out(row)


@admin_router.delete("/testimonials/{tid}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_testimonial(
    request: Request, session: SessionDep, admin: CurrentSiteAdmin, tid: uuid.UUID
) -> None:
    row = await _testimonial(session, tid)
    await _audit_row(session, admin, request, "testimonial.delete", "testimonial", row.id,
                     {"author": row.author})  # fmt: skip
    await session.delete(row)


@admin_router.post("/testimonials/reorder", response_model=list[TestimonialAdminOut])
async def reorder_testimonials(
    request: Request, session: SessionDep, admin: CurrentSiteAdmin, body: ReorderIn
) -> list[dict[str, Any]]:
    existing = {i for (i,) in (await session.execute(select(Testimonial.id))).all()}
    if set(body.ids) != existing or len(body.ids) != len(existing):
        raise Invalid("Send every testimonial exactly once.")
    for position, tid in enumerate(body.ids):
        await session.execute(
            update(Testimonial).where(Testimonial.id == tid).values(position=position)
        )
    await _audit_row(session, admin, request, "testimonial.reorder", "testimonial", "all")
    return await list_testimonials(session, admin)
