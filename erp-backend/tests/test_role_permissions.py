"""The CEO edits which screens each role may open.

What matters, checked over real HTTP: only the CEO can read or change the matrix; a change binds
the API on the next request (not just the menu); the guard rails hold (the CEO's own screens, the
``users`` screen, a role left with nothing); every change is audited; and the server picks the
saved screens up again after a restart.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import rbac
from app.core.rbac import GRANTABLE_MODULES, ROLE_MODULES, can_see, default_modules
from app.domain.audit.models import AuditEvent
from app.domain.auth.permissions import RoleModuleAccess, load_into_memory
from app.domain.masters.models import Role

pytestmark = pytest.mark.phase2


@pytest.fixture(autouse=True)
def _restore_shipped_screens() -> Iterator[None]:
    """``ROLE_MODULES`` is process-wide, so a test that edits it must not leak into the next."""
    yield
    for role in Role:
        if role not in rbac.LOCKED_ROLES:
            rbac.set_role_modules(role, None)


def _mods(role: Role) -> list[str]:
    return sorted(default_modules(role))


async def test_the_shipped_screens_are_unchanged() -> None:
    assert can_see(Role.FINANCE, "warehouse") and can_see(Role.EXPERIENCE, "events")
    assert not can_see(Role.EXPERIENCE, "cash") and not can_see(Role.EXPERIENCE, "warehouse")
    assert ROLE_MODULES[Role.TEAM] == frozenset({"workspace", "chat"})
    assert GRANTABLE_MODULES == frozenset().union(
        *(m for m in rbac.DEFAULT_ROLE_MODULES.values() if isinstance(m, frozenset))
    )


@pytest.mark.parametrize("role", [Role.FINANCE, Role.PM, Role.SALES, Role.EXPERIENCE])
async def test_only_the_ceo_reaches_the_screen(client_for, api: str, role: Role) -> None:
    client = await client_for(role)
    assert (await client.get(f"{api}/permissions/modules")).status_code == 403
    body = {"modules": ["dashboard"]}
    assert (await client.put(f"{api}/permissions/modules/team", json=body)).status_code == 403
    assert (await client.post(f"{api}/permissions/modules/team/reset")).status_code == 403


async def test_the_matrix_lists_every_role(client_for, api: str) -> None:
    client = await client_for(Role.CEO)
    body = (await client.get(f"{api}/permissions/modules")).json()
    keys = {m["key"] for m in body["modules"]}
    assert keys and "users" not in keys
    roles = {r["role"]: r for r in body["roles"]}
    assert set(roles) == {r.value for r in Role}
    assert roles["ceo"]["locked"] and not roles["pm"]["locked"]
    assert sorted(roles["pm"]["modules"]) == _mods(Role.PM) and not roles["pm"]["customised"]


async def test_a_granted_screen_opens_the_api_on_the_next_request(client_for, api: str) -> None:
    warehouse = await client_for(Role.EXPERIENCE)
    assert (await warehouse.get(f"{api}/fixed-assets")).status_code == 403

    ceo = await client_for(Role.CEO)
    wanted = [*_mods(Role.EXPERIENCE), "fixedassets"]
    done = await ceo.put(f"{api}/permissions/modules/experience", json={"modules": wanted})
    assert done.status_code == 200, done.text
    row = next(r for r in done.json()["roles"] if r["role"] == "experience")
    assert row["customised"] and "fixedassets" in row["modules"] and row["updated_by"]

    warehouse = await client_for(Role.EXPERIENCE)
    assert (await warehouse.get(f"{api}/fixed-assets")).status_code == 200
    assert "fixedassets" in (await warehouse.get(f"{api}/auth/me")).json()["modules"]


async def test_a_removed_screen_closes_the_api(client_for, api: str) -> None:
    finance = await client_for(Role.FINANCE)
    assert (await finance.get(f"{api}/fixed-assets")).status_code == 200

    ceo = await client_for(Role.CEO)
    kept = [m for m in _mods(Role.FINANCE) if m not in {"fixedassets", "accounting", "finance"}]
    saved = await ceo.put(f"{api}/permissions/modules/finance", json={"modules": kept})
    assert saved.status_code == 200

    finance = await client_for(Role.FINANCE)
    assert (await finance.get(f"{api}/fixed-assets")).status_code == 403
    assert "accounting" not in (await finance.get(f"{api}/auth/me")).json()["modules"]


async def test_the_guard_rails(client_for, api: str) -> None:
    ceo = await client_for(Role.CEO)
    url = f"{api}/permissions/modules"
    assert (await ceo.put(f"{url}/ceo", json={"modules": ["dashboard"]})).status_code == 422
    for bad in (["dashboard", "users"], ["dashboard", "permissions"], ["nonsense"], []):
        assert (await ceo.put(f"{url}/pm", json={"modules": bad})).status_code == 422, bad
    assert (await ceo.put(f"{url}/nobody", json={"modules": ["dashboard"]})).status_code == 404
    assert (await ceo.post(f"{url}/ceo/reset")).status_code == 422
    # nothing above changed anything
    assert ROLE_MODULES[Role.PM] == rbac.DEFAULT_ROLE_MODULES[Role.PM]


async def test_saving_the_shipped_set_clears_the_customisation(
    client_for, api: str, db: AsyncSession
) -> None:
    ceo = await client_for(Role.CEO)
    url = f"{api}/permissions/modules/sales"
    await ceo.put(url, json={"modules": ["dashboard", "crm"]})
    assert (await db.execute(select(RoleModuleAccess))).scalars().all()

    out = await ceo.put(url, json={"modules": _mods(Role.SALES)})
    assert next(r for r in out.json()["roles"] if r["role"] == "sales")["customised"] is False
    assert not (await db.execute(select(RoleModuleAccess))).scalars().all()


async def test_reset_restores_the_shipped_screens(client_for, api: str) -> None:
    ceo = await client_for(Role.CEO)
    await ceo.put(f"{api}/permissions/modules/pm", json={"modules": ["dashboard"]})
    assert ROLE_MODULES[Role.PM] == frozenset({"dashboard"})
    out = await ceo.post(f"{api}/permissions/modules/pm/reset")
    assert out.status_code == 200
    assert ROLE_MODULES[Role.PM] == rbac.DEFAULT_ROLE_MODULES[Role.PM]
    assert next(r for r in out.json()["roles"] if r["role"] == "pm")["customised"] is False


async def test_every_change_is_audited(client_for, api: str, db: AsyncSession) -> None:
    ceo = await client_for(Role.CEO)
    wider = {"modules": ["workspace", "chat", "dashboard"]}
    await ceo.put(f"{api}/permissions/modules/team", json=wider)
    await ceo.post(f"{api}/permissions/modules/team/reset")
    rows = (
        await db.execute(
            select(AuditEvent).where(AuditEvent.entity_type == "role").order_by(AuditEvent.at)
        )
    ).scalars().all()
    assert [r.action for r in rows] == ["role_modules.update", "role_modules.reset"]
    assert rows[0].entity_id == "team" and rows[0].detail["added"] == ["dashboard"]
    assert rows[0].actor_label.startswith("rahmat") or "@" in rows[0].actor_label
    assert rows[1].detail["removed"] == ["dashboard"]


async def test_saved_screens_survive_a_restart(client_for, api: str, db: AsyncSession) -> None:
    ceo = await client_for(Role.CEO)
    await ceo.put(f"{api}/permissions/modules/pm", json={"modules": ["dashboard", "projects"]})

    rbac.set_role_modules(Role.PM, None)  # what a fresh process starts with
    assert ROLE_MODULES[Role.PM] == rbac.DEFAULT_ROLE_MODULES[Role.PM]
    await load_into_memory(db)
    assert ROLE_MODULES[Role.PM] == frozenset({"dashboard", "projects"})


async def test_a_stale_row_cannot_lock_a_role_out(db: AsyncSession) -> None:
    """A row naming only screens that no longer exist falls back to the shipped set."""
    db.add(RoleModuleAccess(role="team", modules=["retired-screen"]))
    await db.flush()
    await load_into_memory(db)
    assert ROLE_MODULES[Role.TEAM] == rbac.DEFAULT_ROLE_MODULES[Role.TEAM]
