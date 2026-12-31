"""Document settings (logo, colours, bank box, contacts, signatures) and quotation line text."""

from __future__ import annotations

import base64

import pytest
from httpx import AsyncClient

from app.domain.masters.models import Role

pytestmark = pytest.mark.phase4

# 1x1 PNG: the real header, so the magic-byte check passes.
PNG = "data:image/png;base64," + base64.b64encode(
    b"\x89PNG\r\n\x1a\n" + b"\x00" * 24
).decode()
FAKE_PNG = "data:image/png;base64," + base64.b64encode(b"not a picture at all").decode()


async def test_defaults_are_served_to_any_login(client_for, api: str) -> None:
    pm = await client_for(Role.PM)
    response = await pm.get(f"{api}/document-settings")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["primary_color"] == "#0A1424"
    assert body["accent_color"] == "#C6A15B"
    assert body["logo_data"] is None
    assert body["signatories"] == []


async def test_ceo_can_save_and_read_back(client: AsyncClient, api: str) -> None:
    response = await client.patch(
        f"{api}/document-settings",
        json={
            "logo_data": PNG,
            "logo_height": 70,
            "accent_color": "#aa8844",
            "bank_name": "BCA",
            "bank_account_name": "PT Oscenia",
            "bank_account_no": "123-456",
            "contact_email": "finance@example.com",
            "signatories": [
                {"id": "a", "label": "Approved by", "name": "Ayu", "title": "CEO", "signature": PNG}
            ],
        },
    )
    assert response.status_code == 200, response.text
    body = (await client.get(f"{api}/document-settings")).json()
    assert body["logo_data"] == PNG
    assert body["logo_height"] == 70
    assert body["accent_color"] == "#AA8844"
    assert body["bank_account_no"] == "123-456"
    assert body["signatories"][0]["name"] == "Ayu"


async def test_a_partial_save_keeps_the_rest_and_empty_clears_a_picture(
    client: AsyncClient, api: str
) -> None:
    await client.patch(f"{api}/document-settings", json={"logo_data": PNG, "bank_name": "BCA"})
    await client.patch(f"{api}/document-settings", json={"contact_website": "example.com"})
    body = (await client.get(f"{api}/document-settings")).json()
    assert body["logo_data"] == PNG and body["bank_name"] == "BCA"

    await client.patch(f"{api}/document-settings", json={"logo_data": ""})
    assert (await client.get(f"{api}/document-settings")).json()["logo_data"] is None


@pytest.mark.parametrize(
    "payload",
    [
        {"logo_data": FAKE_PNG},
        {"logo_data": "https://example.com/logo.png"},
        {"primary_color": "navy"},
        {"logo_height": 5000},
        {"signatories": [{"id": "x", "signature": FAKE_PNG}]},
        {"signatories": [{"id": "x"}, {"id": "x"}]},
    ],
)
async def test_bad_input_is_refused(client: AsyncClient, api: str, payload: dict) -> None:
    response = await client.patch(f"{api}/document-settings", json=payload)
    assert response.status_code == 422, response.text


@pytest.mark.parametrize("role", [Role.PM, Role.SALES, Role.EXPERIENCE])
async def test_other_roles_cannot_change_it(client_for, api: str, role: Role) -> None:
    other = await client_for(role)
    response = await other.patch(f"{api}/document-settings", json={"bank_name": "X"})
    assert response.status_code == 403


async def test_finance_can_change_it(client_for, api: str) -> None:
    finance = await client_for(Role.FINANCE)
    response = await finance.patch(f"{api}/document-settings", json={"bank_name": "BCA"})
    assert response.status_code == 200, response.text


async def test_quotation_lines_keep_details_and_quantity_text(
    client: AsyncClient, api: str
) -> None:
    created = await client.post(f"{api}/clients", json={"name": "Aurora Bank"})
    quote = await client.post(
        f"{api}/quotations",
        json={
            "client_id": created.json()["id"],
            "event_type": "Summit",
            "event_date": "2026-11-18",
            "lines": [
                {
                    "label": "Venue",
                    "amount": "1000000",
                    "est_cost": "700000",
                    "details": "Ballroom\nSound and lights",
                    "qty_label": "2 days",
                },
                {"label": "Staff", "amount": "500000", "est_cost": "300000"},
            ],
        },
    )
    assert quote.status_code == 201, quote.text
    lines = quote.json()["lines"]
    assert lines[0]["details"] == "Ballroom\nSound and lights"
    assert lines[0]["qty_label"] == "2 days"
    assert lines[1]["details"] is None and lines[1]["qty_label"] is None


# --- the look is frozen onto a document when it is issued ---------------------------------------


async def _set_bank(client: AsyncClient, api: str, bank: str) -> None:
    response = await client.patch(
        f"{api}/document-settings", json={"bank_name": bank, "bank_account_no": "111"}
    )
    assert response.status_code == 200, response.text


async def test_a_sent_quotation_keeps_the_look_it_was_sent_with(
    client: AsyncClient, api: str
) -> None:
    from test_ar import _quote

    await _set_bank(client, api, "BCA")
    draft = await _quote(client, api)
    assert draft["doc_look_id"] is None, "a draft still follows the current look"

    sent = (await client.post(f"{api}/quotations/{draft['id']}/send")).json()
    old = sent["doc_look_id"]
    assert old is not None

    # The company changes its bank afterwards.
    await _set_bank(client, api, "Mandiri")

    again = next(
        q for q in (await client.get(f"{api}/quotations")).json() if q["id"] == draft["id"]
    )
    assert again["doc_look_id"] == old, "an issued quotation is not re-pointed"
    frozen = (await client.get(f"{api}/document-settings/versions/{old}")).json()
    assert frozen["bank_name"] == "BCA"
    assert (await client.get(f"{api}/document-settings")).json()["bank_name"] == "Mandiri"

    # A quotation sent after the change takes the new look.
    other = await _quote(client, api, name="Meridian")
    new = (await client.post(f"{api}/quotations/{other['id']}/send")).json()["doc_look_id"]
    assert new != old
    latest = (await client.get(f"{api}/document-settings/versions/{new}")).json()
    assert latest["bank_name"] == "Mandiri"


async def test_the_same_look_is_stored_once(client: AsyncClient, api: str) -> None:
    from test_ar import _quote

    await _set_bank(client, api, "BCA")
    ids = set()
    for name in ("Aurora Bank", "Meridian", "TechNusa"):
        q = await _quote(client, api, name=name)
        ids.add((await client.post(f"{api}/quotations/{q['id']}/send")).json()["doc_look_id"])
    assert len(ids) == 1


async def test_a_raised_invoice_keeps_the_look_it_was_raised_with(
    client: AsyncClient, api: str
) -> None:
    from test_ar import _confirmed

    await _set_bank(client, api, "BCA")
    project = await _confirmed(client, api)
    invoices = (
        await client.get(f"{api}/invoices", params={"project_id": project["id"]})
    ).json()
    scheduled = next(i for i in invoices if i["status"] == "Scheduled")
    assert scheduled["doc_look_id"] is None

    issued = (await client.post(f"{api}/invoices/{scheduled['id']}/issue")).json()
    old = issued["doc_look_id"]
    assert old is not None

    await _set_bank(client, api, "Mandiri")
    refreshed = next(
        i
        for i in (await client.get(f"{api}/invoices", params={"project_id": project["id"]})).json()
        if i["id"] == scheduled["id"]
    )
    assert refreshed["doc_look_id"] == old
    frozen = (await client.get(f"{api}/document-settings/versions/{old}")).json()
    assert frozen["bank_name"] == "BCA"


async def test_an_unknown_look_version_is_not_found(client: AsyncClient, api: str) -> None:
    assert (await client.get(f"{api}/document-settings/versions/999999")).status_code == 404

async def test_the_company_address_is_part_of_the_frozen_look(
    client: AsyncClient, api: str
) -> None:
    from test_ar import _quote

    r = await client.patch(
        f"{api}/document-settings",
        json={"company_name": "PT Oscenia Kreasi Prima", "company_address": "Jl. Taman Keongmas 1"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["company_address"] == "Jl. Taman Keongmas 1"

    draft = await _quote(client, api)
    sent = (await client.post(f"{api}/quotations/{draft['id']}/send")).json()
    await client.patch(f"{api}/document-settings", json={"company_address": "Jl. Baru 9"})
    frozen = (await client.get(f"{api}/document-settings/versions/{sent['doc_look_id']}")).json()
    assert frozen["company_address"] == "Jl. Taman Keongmas 1"
    assert (await client.get(f"{api}/document-settings")).json()["company_address"] == "Jl. Baru 9"


async def test_a_client_keeps_a_billing_address(client: AsyncClient, api: str) -> None:
    made = await client.post(
        f"{api}/clients", json={"name": "AIMS", "address": "Jl. Sudirman 5, Jakarta"}
    )
    assert made.status_code == 201, made.text
    assert made.json()["address"] == "Jl. Sudirman 5, Jakarta"
    fixed = await client.patch(
        f"{api}/clients/{made.json()['id']}", json={"address": "Jl. Thamrin 1, Jakarta"}
    )
    assert fixed.json()["address"] == "Jl. Thamrin 1, Jakarta"
    listed = {c["id"]: c for c in (await client.get(f"{api}/clients")).json()}
    assert listed[made.json()["id"]]["address"] == "Jl. Thamrin 1, Jakarta"
