"""The website admin: its own login, the portfolio it edits, and the public API the site reads."""

from __future__ import annotations

import io
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from httpx import AsyncClient
from PIL import Image
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.core.storage import LocalDiskStorage, set_storage
from app.domain.audit.models import AuditEvent
from app.domain.site.auth import CSRF_HEADER
from app.domain.site.models import SiteAdmin

EMAIL = "editor@oscenia-site.test"
PASSWORD = "a-long-test-passphrase"
H = {CSRF_HEADER: "1"}


@pytest.fixture(autouse=True)
def disk(tmp_path: Path) -> Iterator[LocalDiskStorage]:
    backend = LocalDiskStorage(tmp_path)
    set_storage(backend)
    yield backend
    set_storage(None)


@pytest.fixture
async def admin(db: AsyncSession) -> SiteAdmin:
    row = SiteAdmin(email=EMAIL, full_name="Editor", password_hash=hash_password(PASSWORD))
    db.add(row)
    await db.flush()
    return row


async def sign_in(client: AsyncClient, api: str, password: str = PASSWORD) -> Any:
    return await client.post(f"{api}/site-admin/login", json={"email": EMAIL, "password": password})


def png(colour: str = "red") -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (40, 30), colour).save(out, "PNG")
    return out.getvalue()


async def upload(client: AsyncClient, api: str, kind: str = "image", colour: str = "red") -> str:
    r = await client.post(
        f"{api}/site-admin/uploads/{kind}",
        files={"file": ("p.png", png(colour), "image/png")},
        headers=H,
    )
    assert r.status_code == 201, r.text
    return r.json()["key"]


def project(**over: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "slug": "brand-z",
        "client": "Brand Z",
        "event_type": 2,
        "logo_key": None,
        "tile_key": "/services/event-1.webp",
        "hero_key": None,
        "intro_en": "An intro.",
        "body_en": "The full story.",
        "intro_id": "Pengantar.",
        "body_id": "Kisah lengkap.",
        "published": True,
        "gallery": ["/services/event-2.webp"],
    }
    body.update(over)
    return body


# --- sign-in ---------------------------------------------------------------------------------


async def test_a_correct_login_sets_a_cookie_and_opens_the_admin(
    anon_client: AsyncClient, api: str, admin: SiteAdmin
) -> None:
    r = await sign_in(anon_client, api)
    assert r.status_code == 200 and r.json()["email"] == EMAIL
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    assert (await anon_client.get(f"{api}/site-admin/me")).json()["email"] == EMAIL


async def test_every_failure_reads_the_same(
    anon_client: AsyncClient, api: str, admin: SiteAdmin
) -> None:
    wrong = await sign_in(anon_client, api, "nope-nope-nope")
    unknown = await anon_client.post(
        f"{api}/site-admin/login", json={"email": "who@nowhere.test", "password": "x"}
    )
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json()["detail"] == unknown.json()["detail"]


async def test_five_wrong_passwords_lock_the_account(
    anon_client: AsyncClient, api: str, admin: SiteAdmin
) -> None:
    for _ in range(5):
        assert (await sign_in(anon_client, api, "wrong-wrong")).status_code == 401
    locked = await sign_in(anon_client, api)  # even the right one, now
    assert locked.status_code == 429 and locked.json()["retry_after"] > 0


async def test_a_disabled_admin_cannot_sign_in(
    anon_client: AsyncClient, api: str, admin: SiteAdmin
) -> None:
    admin.active = False
    assert (await sign_in(anon_client, api)).status_code == 401


async def test_the_admin_api_needs_a_login(anon_client: AsyncClient, api: str) -> None:
    assert (await anon_client.get(f"{api}/site-admin/projects")).status_code == 401
    assert (await anon_client.get(f"{api}/site-admin/me")).status_code == 401


async def test_an_erp_token_does_not_open_the_website_admin(
    client_for: Any, anon_client: AsyncClient, api: str
) -> None:
    from app.domain.masters.models import Role

    ceo = await client_for(Role.CEO)  # sends the ERP's bearer token
    assert (await ceo.get(f"{api}/site-admin/projects")).status_code == 401
    token = ceo.headers["Authorization"].split()[1]
    ceo.headers.pop("Authorization")
    ceo.cookies.set("oscenia_site_admin", token, path="/api/v1/site-admin")
    assert (await ceo.get(f"{api}/site-admin/projects")).status_code == 401


async def test_a_website_session_does_not_open_the_erp(
    anon_client: AsyncClient, api: str, admin: SiteAdmin
) -> None:
    await sign_in(anon_client, api)
    cookie = anon_client.cookies.get("oscenia_site_admin")
    assert cookie
    anon_client.headers["Authorization"] = f"Bearer {cookie}"
    assert (await anon_client.get(f"{api}/auth/me")).status_code == 401


async def test_a_change_without_the_header_is_refused(
    anon_client: AsyncClient, api: str, admin: SiteAdmin
) -> None:
    await sign_in(anon_client, api)
    r = await anon_client.post(f"{api}/site-admin/projects", json=project())
    assert r.status_code == 403


async def test_changing_the_password_ends_other_sessions(
    anon_client: AsyncClient, api: str, admin: SiteAdmin
) -> None:
    await sign_in(anon_client, api)
    old = anon_client.cookies.get("oscenia_site_admin")
    r = await anon_client.post(
        f"{api}/site-admin/password",
        json={"current": PASSWORD, "new": "another-long-passphrase"},
        headers=H,
    )
    assert r.status_code == 200
    anon_client.cookies.clear()
    anon_client.cookies.set("oscenia_site_admin", old, path="/api/v1/site-admin")
    assert (await anon_client.get(f"{api}/site-admin/me")).status_code == 401


# --- the public site -------------------------------------------------------------------------


async def test_the_site_starts_with_its_six_projects(anon_client: AsyncClient, api: str) -> None:
    r = await anon_client.get(f"{api}/site/portfolio")
    assert r.status_code == 200
    rows = r.json()
    assert [p["slug"] for p in rows] == [f"brand-{c}" for c in "abcdef"]
    assert rows[0]["tile_url"] == "/services/event-1.webp"
    case = (await anon_client.get(f"{api}/site/portfolio/brand-a")).json()
    assert case["intro"]["en"] and case["intro"]["id"] and len(case["gallery"]) == 6
    assert "cache-control" in {k.lower() for k in r.headers}


async def test_hidden_projects_are_not_public(
    anon_client: AsyncClient, api: str, admin: SiteAdmin
) -> None:
    await sign_in(anon_client, api)
    first = (await anon_client.get(f"{api}/site-admin/projects")).json()[0]
    hide = await anon_client.post(
        f"{api}/site-admin/projects/{first['id']}/visibility?published=false", headers=H
    )
    assert hide.status_code == 200
    anon_client.cookies.clear()
    slugs = [p["slug"] for p in (await anon_client.get(f"{api}/site/portfolio")).json()]
    assert first["slug"] not in slugs and len(slugs) == 5
    assert (await anon_client.get(f"{api}/site/portfolio/{first['slug']}")).status_code == 404


# --- editing ---------------------------------------------------------------------------------


async def test_a_project_needs_indonesian_text_as_well(
    anon_client: AsyncClient, api: str, admin: SiteAdmin
) -> None:
    await sign_in(anon_client, api)
    for field in ("intro_id", "body_id", "intro_en", "body_en", "client"):
        r = await anon_client.post(
            f"{api}/site-admin/projects", json=project(**{field: "   "}), headers=H
        )
        assert r.status_code == 422, field


async def test_create_edit_reorder_and_delete(
    anon_client: AsyncClient, api: str, admin: SiteAdmin
) -> None:
    await sign_in(anon_client, api)
    made = await anon_client.post(f"{api}/site-admin/projects", json=project(), headers=H)
    assert made.status_code == 201, made.text
    pid = made.json()["id"]
    assert made.json()["position"] == 6

    dupe = await anon_client.post(f"{api}/site-admin/projects", json=project(), headers=H)
    assert dupe.status_code == 409

    edit = await anon_client.put(
        f"{api}/site-admin/projects/{pid}",
        json=project(client="Brand Zed", intro_id="Baru."),
        headers=H,
    )
    assert edit.status_code == 200 and edit.json()["client"] == "Brand Zed"
    assert (
        await anon_client.put(
            f"{api}/site-admin/projects/{pid}", json=project(slug="brand-y"), headers=H
        )
    ).status_code == 422  # the address is fixed

    everyone = [p["id"] for p in (await anon_client.get(f"{api}/site-admin/projects")).json()]
    assert (
        await anon_client.post(
            f"{api}/site-admin/projects/reorder", json={"ids": everyone[:3]}, headers=H
        )
    ).status_code == 422
    flipped = list(reversed(everyone))
    r = await anon_client.post(
        f"{api}/site-admin/projects/reorder", json={"ids": flipped}, headers=H
    )
    assert [p["id"] for p in r.json()] == flipped

    assert (
        await anon_client.delete(f"{api}/site-admin/projects/{pid}", headers=H)
    ).status_code == 204
    assert (await anon_client.get(f"{api}/site/portfolio/brand-z")).status_code == 404


async def test_changes_are_audited(
    anon_client: AsyncClient, api: str, admin: SiteAdmin, db: AsyncSession
) -> None:
    await sign_in(anon_client, api)
    await anon_client.post(f"{api}/site-admin/projects", json=project(), headers=H)
    rows = (
        (await db.execute(select(AuditEvent).where(AuditEvent.action == "portfolio.create")))
        .scalars()
        .all()
    )
    assert rows and EMAIL in rows[-1].actor_label


# --- images ----------------------------------------------------------------------------------


async def test_an_uploaded_image_is_served_publicly_once_a_project_uses_it(
    anon_client: AsyncClient, api: str, admin: SiteAdmin
) -> None:
    await sign_in(anon_client, api)
    key = await upload(anon_client, api)
    url = f"{api}/site/media/{key}"
    assert (await anon_client.get(url)).status_code == 404  # nobody uses it yet

    made = await anon_client.post(
        f"{api}/site-admin/projects", json=project(tile_key=key, gallery=[key]), headers=H
    )
    assert made.status_code == 201, made.text
    anon_client.cookies.clear()
    shown = await anon_client.get(url)
    assert shown.status_code == 200 and shown.headers["content-type"].startswith("image/")
    assert "immutable" in shown.headers["cache-control"]
    tile = (await anon_client.get(f"{api}/site/portfolio/brand-z")).json()["tile_url"]
    assert tile.endswith(key)


async def test_fake_and_unsafe_images_are_refused(
    anon_client: AsyncClient, api: str, admin: SiteAdmin
) -> None:
    await sign_in(anon_client, api)
    svg = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
    for name, data, mime in [
        ("x.svg", svg, "image/svg+xml"),
        ("x.png", b"MZ not an image at all", "image/png"),
        ("x.png", b"", "image/png"),
    ]:
        r = await anon_client.post(
            f"{api}/site-admin/uploads/image", files={"file": (name, data, mime)}, headers=H
        )
        assert r.status_code in (415, 422), (name, r.status_code)
    assert (
        await anon_client.post(
            f"{api}/site-admin/uploads/nonsense",
            files={"file": ("a.png", png(), "image/png")},
            headers=H,
        )
    ).status_code == 404


async def test_the_media_route_never_serves_other_files(
    anon_client: AsyncClient, api: str, disk: LocalDiskStorage
) -> None:
    from app.core.storage import ATTACHMENT

    stored = disk.save(
        io.BytesIO(png()), kind=ATTACHMENT, content_type="image/png", filename="finance.png"
    )
    assert (await anon_client.get(f"{api}/site/media/{stored.storage_key}")).status_code == 404
    assert (await anon_client.get(f"{api}/site/media/../../etc/passwd")).status_code == 404


async def test_a_project_cannot_name_an_image_that_is_not_there(
    anon_client: AsyncClient, api: str, admin: SiteAdmin
) -> None:
    await sign_in(anon_client, api)
    ghost = "ab/cd/" + "e" * 64 + ".webp"
    for body in (
        project(tile_key=ghost),
        project(gallery=["/etc/passwd"]),
        project(logo_key="/services/../x.webp"),
    ):
        r = await anon_client.post(f"{api}/site-admin/projects", json=body, headers=H)
        assert r.status_code == 422
