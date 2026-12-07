"""Which screens each role may open, editable by the CEO.

The shipped policy lives in ``app.core.rbac`` (``DEFAULT_ROLE_MODULES``). A role the CEO has
customised has one row in ``role_module_access`` holding the screens it may open; a role with no
row uses the shipped set. At start-up (``load_into_memory``) and after every save the rows are
applied to ``ROLE_MODULES`` in place, which is the table every ``can_see`` check, the access policy
(``app.core.access``) and ``/auth/me`` already read, so the menu and the API cannot disagree.

Guard rails, because this is the screen that can lock people out:

* only the CEO reaches it (``manage_users``), and the CEO's own screens are not editable;
* ``users`` and ``permissions`` are not grantable: they stay the CEO's alone;
* a role keeps at least one screen, so a login never opens onto nothing;
* every save and every reset is audited with the old and new lists and who made the change;
* the change binds the API on the next request (``can_see`` reads the live table); the menu follows
  when the person's browser next asks ``/auth/me``.

The live table is process memory, and the API runs one worker (``--workers 1``). A second worker
would have to reload from the table on each request; that is noted in ``deploy/vps/README.md``.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field
from sqlalchemy import DateTime, ForeignKey, String, delete, func, select
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.dialects.postgresql import UUID as PgUUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from app.core.deps import ManagesUsers
from app.core.errors import Invalid, NotFound
from app.core.rbac import (
    GRANTABLE_MODULES,
    LOCKED_ROLES,
    MODULE_CATALOGUE,
    ROLE_META,
    default_modules,
    set_role_modules,
)
from app.core.schemas import Schema
from app.db.base import Base
from app.db.session import SessionDep
from app.domain.audit.service import record_audit
from app.domain.masters.models import Role, User


class RoleModuleAccess(Base):
    """The screens a customised role may open. No row means the shipped set."""

    __tablename__ = "role_module_access"

    role: Mapped[str] = mapped_column(String(20), primary_key=True)
    modules: Mapped[list[str]] = mapped_column(ARRAY(String(40)))
    updated_by: Mapped[uuid.UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


async def load_into_memory(session: AsyncSession) -> None:
    """Apply what the CEO saved over the shipped screens. Called once at start-up."""
    rows = (await session.execute(select(RoleModuleAccess))).scalars().all()
    saved = {r.role: r for r in rows}
    for role in Role:
        if role in LOCKED_ROLES:
            continue
        row = saved.get(role.value)
        # A module that no longer exists (renamed in a later release) is dropped, never trusted;
        # if nothing valid is left the shipped screens apply, so a stale row locks nobody out.
        kept = frozenset(row.modules) & GRANTABLE_MODULES if row is not None else frozenset()
        set_role_modules(role, kept or None)


def _role(value: str) -> Role:
    try:
        return Role(value)
    except ValueError:
        raise NotFound("No such role.") from None


def _editable(role: Role) -> None:
    if role in LOCKED_ROLES:
        raise Invalid(
            f"The {ROLE_META[role]['label']} role keeps every screen and cannot be edited."
        )


async def _rows(session: AsyncSession) -> dict[str, tuple[RoleModuleAccess, str | None]]:
    out = await session.execute(
        select(RoleModuleAccess, User.full_name).outerjoin(
            User, User.id == RoleModuleAccess.updated_by
        )
    )
    return {row.role: (row, name) for row, name in out.all()}


def _order(modules: set[str] | frozenset[str] | list[str]) -> list[str]:
    keys = set(modules)
    return [key for key, _, _ in MODULE_CATALOGUE if key in keys]


class ModuleOut(Schema):
    key: str
    label: str
    group: str


class RoleAccessOut(Schema):
    role: str
    label: str
    subtitle: str
    #: The CEO: shown, never editable.
    locked: bool
    modules: list[str]
    defaults: list[str]
    customised: bool
    updated_at: datetime | None
    updated_by: str | None


class AccessMatrixOut(Schema):
    modules: list[ModuleOut]
    roles: list[RoleAccessOut]


async def matrix(session: AsyncSession) -> AccessMatrixOut:
    saved = await _rows(session)
    roles: list[RoleAccessOut] = []
    for role in Role:
        defaults = _order(default_modules(role))
        row, name = saved.get(role.value, (None, None))
        customised = row is not None and role not in LOCKED_ROLES
        modules = _order(row.modules) if customised and row is not None else defaults
        roles.append(
            RoleAccessOut(
                role=role.value,
                label=ROLE_META[role]["label"],
                subtitle=ROLE_META[role]["subtitle"],
                locked=role in LOCKED_ROLES,
                modules=modules,
                defaults=defaults,
                customised=customised,
                updated_at=row.updated_at if customised and row is not None else None,
                updated_by=name if customised else None,
            )
        )
    return AccessMatrixOut(
        modules=[ModuleOut(key=k, label=lb, group=g) for k, lb, g in MODULE_CATALOGUE],
        roles=roles,
    )


async def save_role(
    session: AsyncSession,
    role: Role,
    modules: list[str],
    *,
    actor: User,
    request: Request | None = None,
) -> None:
    """Make ``modules`` this role's screens. Saving the shipped set removes the customisation."""
    _editable(role)
    wanted = set(modules)
    unknown = sorted(wanted - GRANTABLE_MODULES)
    if unknown:
        raise Invalid(f"These cannot be granted: {', '.join(unknown)}.")
    if not wanted:
        raise Invalid("A role needs at least one screen, or its people could not use the app.")

    existing = (
        await session.execute(
            select(RoleModuleAccess).where(RoleModuleAccess.role == role.value).with_for_update()
        )
    ).scalar_one_or_none()
    before = _order(existing.modules) if existing is not None else _order(default_modules(role))
    after = _order(wanted)

    shipped = wanted == set(default_modules(role))
    if shipped:
        if existing is not None:
            await session.execute(
                delete(RoleModuleAccess).where(RoleModuleAccess.role == role.value)
            )
    elif existing is None:
        session.add(RoleModuleAccess(role=role.value, modules=after, updated_by=actor.id))
    else:
        existing.modules = after
        existing.updated_by = actor.id
        existing.updated_at = func.now()

    await _audit(session, role, before, after, "role_modules.update", actor, request)
    # The server starts enforcing the new screens only once they are safely stored: a failed
    # commit must not leave this process enforcing something the database does not hold.
    await session.commit()
    set_role_modules(role, None if shipped else frozenset(after))


async def reset_role(
    session: AsyncSession, role: Role, *, actor: User, request: Request | None = None
) -> None:
    _editable(role)
    existing = (
        await session.execute(
            select(RoleModuleAccess).where(RoleModuleAccess.role == role.value).with_for_update()
        )
    ).scalar_one_or_none()
    before = _order(existing.modules) if existing is not None else _order(default_modules(role))
    if existing is not None:
        await session.execute(delete(RoleModuleAccess).where(RoleModuleAccess.role == role.value))
    await _audit(
        session, role, before, _order(default_modules(role)), "role_modules.reset", actor, request
    )
    await session.commit()
    set_role_modules(role, None)


async def _audit(
    session: AsyncSession,
    role: Role,
    before: list[str],
    after: list[str],
    action: str,
    actor: User,
    request: Request | None,
) -> None:
    detail: dict[str, Any] = {
        "added": sorted(set(after) - set(before)),
        "removed": sorted(set(before) - set(after)),
    }
    await record_audit(
        session,
        action=action,
        entity_type="role",
        entity_id=role.value,
        actor=actor,
        before={"modules": before},
        after={"modules": after},
        detail=detail,
        request=request,
    )


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------

router = APIRouter(prefix="/permissions", tags=["permissions"])


class RoleModulesIn(BaseModel):
    modules: list[str] = Field(max_length=64)


@router.get("/modules", response_model=AccessMatrixOut)
async def get_matrix(session: SessionDep, user: ManagesUsers) -> AccessMatrixOut:
    """Every role and the screens it may open (CEO only)."""
    return await matrix(session)


@router.put("/modules/{role}", response_model=AccessMatrixOut)
async def put_role(
    session: SessionDep, user: ManagesUsers, role: str, body: RoleModulesIn, request: Request
) -> AccessMatrixOut:
    await save_role(session, _role(role), body.modules, actor=user, request=request)
    return await matrix(session)


@router.post("/modules/{role}/reset", response_model=AccessMatrixOut)
async def reset(
    session: SessionDep, user: ManagesUsers, role: str, request: Request
) -> AccessMatrixOut:
    """Back to the shipped screens for this role."""
    await reset_role(session, _role(role), actor=user, request=request)
    return await matrix(session)
