"""Website admin accounts and the portfolio (Services page) projects they edit."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, SmallInteger, String, Text, func
from sqlalchemy.dialects.postgresql import UUID as PgUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class SiteAdmin(Base):
    """A person who may edit the website. Separate from the ERP's users on purpose."""

    __tablename__ = "site_admins"

    id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(String(254), unique=True)
    full_name: Mapped[str] = mapped_column(String(120), default="")
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    #: Bumped when the password changes, so every older session stops working at once.
    token_version: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PortfolioProject(Base):
    """One tile on the Services page and its case page.

    An image column holds either a storage key (``ab/cd/<sha256>.webp``, uploaded through the
    admin) or a ``/…`` path to a file shipped with the site (the six starting photographs).
    """

    __tablename__ = "portfolio_projects"

    id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    slug: Mapped[str] = mapped_column(String(60), unique=True)
    client: Mapped[str] = mapped_column(String(80))
    #: Index into the site's event-type list (``contact.eventTypes``), so it translates itself.
    event_type: Mapped[int] = mapped_column(SmallInteger, default=0)
    logo_key: Mapped[str | None] = mapped_column(String(200), nullable=True)
    tile_key: Mapped[str] = mapped_column(String(200))
    hero_key: Mapped[str | None] = mapped_column(String(200), nullable=True)
    #: The event's video: plays muted on hover over the tile, and with controls on the case page.
    video_key: Mapped[str | None] = mapped_column(String(200), nullable=True)
    intro_en: Mapped[str] = mapped_column(Text)
    body_en: Mapped[str] = mapped_column(Text)
    intro_id: Mapped[str] = mapped_column(Text)
    body_id: Mapped[str] = mapped_column(Text)
    position: Mapped[int] = mapped_column(Integer, default=0)
    published: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class PortfolioImage(Base):
    """A photo in a project's strip, in display order."""

    __tablename__ = "portfolio_images"

    id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("portfolio_projects.id", ondelete="CASCADE"), index=True
    )
    storage_key: Mapped[str] = mapped_column(String(200))
    position: Mapped[int] = mapped_column(Integer, default=0)


class ClientLogo(Base):
    """One mark in the client and sponsor strip on the Home page."""

    __tablename__ = "client_logos"

    id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(80))
    logo_key: Mapped[str] = mapped_column(String(200))
    position: Mapped[int] = mapped_column(Integer, default=0)
    published: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Testimonial(Base):
    """A client quote on the Home page. ``author`` is the company (and person, if wanted)."""

    __tablename__ = "testimonials"

    id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    quote_en: Mapped[str] = mapped_column(Text)
    #: Optional: the Indonesian site shows the English quote when this is empty.
    quote_id: Mapped[str] = mapped_column(Text, default="", server_default="")
    author: Mapped[str] = mapped_column(String(120))
    position: Mapped[int] = mapped_column(Integer, default=0)
    published: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Inquiry(Base):
    """A Start Your Event form, kept so none is lost if the email cannot be sent."""

    __tablename__ = "site_inquiries"

    id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(254), default="", server_default="")
    company: Mapped[str] = mapped_column(String(120), default="", server_default="")
    phone: Mapped[str] = mapped_column(String(60), default="", server_default="")
    event_type: Mapped[str] = mapped_column(String(80), default="", server_default="")
    guests: Mapped[str] = mapped_column(String(20), default="", server_default="")
    event_date: Mapped[str] = mapped_column(String(20), default="", server_default="")
    details: Mapped[str] = mapped_column(Text, default="", server_default="")
    emailed: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
