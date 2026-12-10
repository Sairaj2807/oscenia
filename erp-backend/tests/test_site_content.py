"""The website's editable Home content (logos, testimonials), event videos and the inquiry form."""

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
from app.domain.site import mail, router
from app.domain.site.auth import CSRF_HEADER
from app.domain.site.models import Inquiry, SiteAdmin

EMAIL = "editor@oscenia-site.test"
PASSWORD = "a-long-test-passphrase"
H = {CSRF_HEADER: "1"}
MP4 = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + b"\x00" * 200


@pytest.fixture(autouse=True)
def disk(tmp_path: Path) -> Iterator[LocalDiskStorage]:
    backend = LocalDiskStorage(tmp_path)
    set_storage(backend)
    yield backend
    set_storage(None)


@pytest.fixture
async def signed_in(anon_client: AsyncClient, api: str, db: AsyncSession) -> AsyncClient:
    db.add(SiteAdmin(email=EMAIL, full_name="Editor", password_hash=hash_password(PASSWORD)))
    await db.flush()
    r = await anon_client.post(
        f"{api}/site-admin/login", json={"email": EMAIL, "password": PASSWORD}
    )
    assert r.status_code == 200
    return anon_client


def png() -> bytes:
    out = io.BytesIO()
    Image.new("RGBA", (40, 30), "red").save(out, "PNG")
    return out.getvalue()


async def upload(
    client: AsyncClient, api: str, kind: str, data: bytes, mime: str, name: str
) -> str:
    r = await client.post(
        f"{api}/site-admin/uploads/{kind}", files={"file": (name, data, mime)}, headers=H
    )
    assert r.status_code == 201, r.text
    return r.json()["key"]


# --- the four categories ---------------------------------------------------------------------


async def test_a_project_must_use_one_of_the_four_categories(
    signed_in: AsyncClient, api: str
) -> None:
    body: dict[str, Any] = {
        "slug": "cat-test", "client": "Cat", "event_type": 4, "tile_key": "/services/event-1.webp",
        "intro_en": "a", "body_en": "b", "intro_id": "c", "body_id": "d",
    }  # fmt: skip
    assert (
        await signed_in.post(f"{api}/site-admin/projects", json=body, headers=H)
    ).status_code == 422
    body["event_type"] = 3
    assert (
        await signed_in.post(f"{api}/site-admin/projects", json=body, headers=H)
    ).status_code == 201


# --- logos -----------------------------------------------------------------------------------


async def test_logos_can_be_added_hidden_reordered_and_deleted(
    signed_in: AsyncClient, api: str
) -> None:
    assert (await signed_in.get(f"{api}/site/logos")).json() == []
    key = await upload(signed_in, api, "logo", png(), "image/png", "a.png")
    a = (
        await signed_in.post(
            f"{api}/site-admin/logos", json={"name": "Acme", "logo_key": key}, headers=H
        )
    ).json()
    key2 = await upload(signed_in, api, "logo", png() + b"", "image/png", "b.png")
    b = (
        await signed_in.post(
            f"{api}/site-admin/logos", json={"name": "Bolt", "logo_key": key2}, headers=H
        )
    ).json()

    public = (await signed_in.get(f"{api}/site/logos")).json()
    assert [x["name"] for x in public] == ["Acme", "Bolt"]
    # The public logo URL really serves the image.
    assert (await signed_in.get(public[0]["logo_url"])).status_code == 200

    r = await signed_in.post(
        f"{api}/site-admin/logos/reorder", json={"ids": [b["id"], a["id"]]}, headers=H
    )
    assert [x["name"] for x in r.json()] == ["Bolt", "Acme"]

    r = await signed_in.put(
        f"{api}/site-admin/logos/{a['id']}",
        json={"name": "Acme", "logo_key": key, "published": False}, headers=H,
    )  # fmt: skip
    assert r.status_code == 200
    assert [x["name"] for x in (await signed_in.get(f"{api}/site/logos")).json()] == ["Bolt"]

    assert (
        await signed_in.delete(f"{api}/site-admin/logos/{b['id']}", headers=H)
    ).status_code == 204
    assert (await signed_in.get(f"{api}/site/logos")).json() == []


async def test_a_logo_must_be_an_uploaded_image(signed_in: AsyncClient, api: str) -> None:
    r = await signed_in.post(
        f"{api}/site-admin/logos", json={"name": "X", "logo_key": "../../etc/passwd"}, headers=H
    )
    assert r.status_code == 422 or r.status_code == 400


async def test_logo_admin_needs_a_login(anon_client: AsyncClient, api: str) -> None:
    assert (await anon_client.get(f"{api}/site-admin/logos")).status_code == 401
    assert (await anon_client.get(f"{api}/site-admin/testimonials")).status_code == 401


# --- testimonials ----------------------------------------------------------------------------


async def test_the_site_starts_with_its_three_testimonials(
    anon_client: AsyncClient, api: str
) -> None:
    rows = (await anon_client.get(f"{api}/site/testimonials")).json()
    assert len(rows) == 3 and rows[0]["quote"]["id"] and rows[0]["author"]


async def test_testimonials_are_editable_and_fall_back_to_english(
    signed_in: AsyncClient, api: str
) -> None:
    created = await signed_in.post(
        f"{api}/site-admin/testimonials",
        json={"quote_en": "Superb.", "quote_id": "", "author": "Acme Corp"}, headers=H,
    )  # fmt: skip
    assert created.status_code == 201
    tid = created.json()["id"]
    public = (await signed_in.get(f"{api}/site/testimonials")).json()
    mine = next(x for x in public if x["author"] == "Acme Corp")
    assert mine["quote"] == {"en": "Superb.", "id": "Superb."}

    r = await signed_in.put(
        f"{api}/site-admin/testimonials/{tid}",
        json={
            "quote_en": "Superb.",
            "quote_id": "Hebat.",
            "author": "Acme Corp",
            "published": False,
        },
        headers=H,
    )  # fmt: skip
    assert r.status_code == 200
    assert all(
        x["author"] != "Acme Corp" for x in (await signed_in.get(f"{api}/site/testimonials")).json()
    )
    assert (
        await signed_in.delete(f"{api}/site-admin/testimonials/{tid}", headers=H)
    ).status_code == 204


async def test_a_blank_testimonial_is_refused(signed_in: AsyncClient, api: str) -> None:
    r = await signed_in.post(
        f"{api}/site-admin/testimonials", json={"quote_en": "  ", "author": "A"}, headers=H
    )
    assert r.status_code == 422


# --- videos ----------------------------------------------------------------------------------


async def test_an_event_video_is_uploaded_saved_and_served(
    signed_in: AsyncClient, api: str
) -> None:
    key = await upload(signed_in, api, "video", MP4, "video/mp4", "clip.mp4")
    assert key.endswith(".mp4")
    body = {
        "slug": "with-video", "client": "Vid", "event_type": 0, "video_key": key,
        "tile_key": "/services/event-1.webp", "intro_en": "a", "body_en": "b",
        "intro_id": "c", "body_id": "d",
    }  # fmt: skip
    r = await signed_in.post(f"{api}/site-admin/projects", json=body, headers=H)
    assert r.status_code == 201 and r.json()["video_url"]
    tile = next(
        t
        for t in (await signed_in.get(f"{api}/site/portfolio")).json()
        if t["slug"] == "with-video"
    )
    assert tile["video_url"] == r.json()["video_url"]
    served = await signed_in.get(tile["video_url"])
    assert served.status_code == 200 and served.headers["content-type"] == "video/mp4"


async def test_a_fake_or_wrong_video_is_refused(signed_in: AsyncClient, api: str) -> None:
    for data, mime, name in [
        (b"not a video at all" * 20, "video/mp4", "x.mp4"),
        (MP4, "video/quicktime", "x.mov"),
        (png(), "video/mp4", "x.mp4"),
    ]:
        r = await signed_in.post(
            f"{api}/site-admin/uploads/video", files={"file": (name, data, mime)}, headers=H
        )
        assert r.status_code in (400, 415, 422), (name, r.text)


# --- the inquiry form ------------------------------------------------------------------------

FORM = {
    "name": "Dana", "email": "dana@client.test", "company": "Client Co", "phone": "+62 811",
    "event_type": "Talent & Entertainment", "guests": "120", "event_date": "2027-03-01",
    "details": "A launch.",
}  # fmt: skip


async def test_an_inquiry_is_saved_and_emailed(
    anon_client: AsyncClient, api: str, db: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    sent: list[dict[str, Any]] = []
    monkeypatch.setattr(mail, "configured", lambda: True)
    monkeypatch.setattr(mail, "send_inquiry", lambda **kw: sent.append(kw))
    r = await anon_client.post(f"{api}/site/inquiry", json=FORM)
    assert r.status_code == 201 and r.json() == {"ok": True}
    assert len(sent) == 1
    assert sent[0]["reply_to"] == "dana@client.test"
    assert "Talent & Entertainment" in sent[0]["body"] and "A launch." in sent[0]["body"]
    row = (await db.execute(select(Inquiry))).scalars().one()
    assert row.emailed is True and row.name == "Dana"


async def test_the_default_recipients_are_the_three_the_client_named() -> None:
    assert mail.recipients() == [
        "official@osceniaevents.com",
        "marissa@osceniaevents.com",
        "evelyne@osceniaevents.com",
    ]


async def test_a_failed_email_still_keeps_the_inquiry(
    anon_client: AsyncClient, api: str, db: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom(**_: Any) -> None:
        raise OSError("smtp down")

    monkeypatch.setattr(mail, "configured", lambda: True)
    monkeypatch.setattr(mail, "send_inquiry", boom)
    r = await anon_client.post(f"{api}/site/inquiry", json=FORM)
    assert r.status_code == 201
    row = (await db.execute(select(Inquiry))).scalars().one()
    assert row.emailed is False


async def test_without_mail_settings_the_inquiry_is_only_saved(
    anon_client: AsyncClient, api: str, db: AsyncSession
) -> None:
    assert not mail.configured()
    assert (await anon_client.post(f"{api}/site/inquiry", json=FORM)).status_code == 201
    assert (await db.execute(select(Inquiry))).scalars().one().emailed is False


async def test_the_honeypot_is_accepted_but_not_kept(
    anon_client: AsyncClient, api: str, db: AsyncSession
) -> None:
    r = await anon_client.post(f"{api}/site/inquiry", json={**FORM, "website": "http://spam"})
    assert r.status_code == 201
    assert (await db.execute(select(Inquiry))).first() is None


async def test_a_bad_email_address_is_refused(anon_client: AsyncClient, api: str) -> None:
    for bad in ["nope", "a@b", "a b@c.d", "x@y.z,evil@z.z"]:
        r = await anon_client.post(f"{api}/site/inquiry", json={**FORM, "email": bad})
        assert r.status_code == 422, bad


async def test_inquiries_are_rate_limited(
    anon_client: AsyncClient, api: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        router, "inquiry_throttle",
        router.Throttle("site-inquiry-test", limit=2, window_seconds=60, block_seconds=60),
    )  # fmt: skip
    codes = [
        (await anon_client.post(f"{api}/site/inquiry", json=FORM)).status_code for _ in range(4)
    ]
    assert codes[:2] == [201, 201] and 429 in codes[2:]


def test_header_values_cannot_carry_extra_headers() -> None:
    assert mail._clean("a\r\nBcc: evil@x.test") == "a Bcc: evil@x.test"
