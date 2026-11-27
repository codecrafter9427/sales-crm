"""M6 saved views CRUD + org isolation."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_saved_view_crud_roundtrip(client: TestClient, admin_token: str) -> None:
    created = client.post(
        "/api/v1/saved-views",
        headers=_auth(admin_token),
        json={
            "name": "M6 Test Qualified",
            "entity_type": "leads",
            "filters": {"status": "qualified", "search": "pilot"},
        },
    )
    assert created.status_code == 201, created.text
    body = created.json()
    view_id = body["id"]
    assert body["filters"]["status"] == "qualified"

    listed = client.get(
        "/api/v1/saved-views?entity_type=leads",
        headers=_auth(admin_token),
    )
    assert listed.status_code == 200
    assert any(v["id"] == view_id for v in listed.json()["items"])

    patched = client.patch(
        f"/api/v1/saved-views/{view_id}",
        headers=_auth(admin_token),
        json={"filters": {"status": "converted"}, "is_default": True},
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["filters"]["status"] == "converted"
    assert patched.json()["is_default"] is True

    deleted = client.delete(
        f"/api/v1/saved-views/{view_id}",
        headers=_auth(admin_token),
    )
    assert deleted.status_code == 204


def test_invalid_entity_type(client: TestClient, admin_token: str) -> None:
    res = client.post(
        "/api/v1/saved-views",
        headers=_auth(admin_token),
        json={"name": "Bad", "entity_type": "invoices", "filters": {}},
    )
    assert res.status_code == 422


def test_saved_views_org_isolation(
    client: TestClient,
    admin_token: str,
    other_token: str,
) -> None:
    created = client.post(
        "/api/v1/saved-views",
        headers=_auth(admin_token),
        json={
            "name": "Acme Only View",
            "entity_type": "deals",
            "filters": {"search": "northwind"},
        },
    )
    assert created.status_code == 201, created.text
    view_id = created.json()["id"]

    hidden = client.get(
        f"/api/v1/saved-views/{view_id}",
        headers=_auth(other_token),
    )
    assert hidden.status_code == 404

    other_list = client.get(
        "/api/v1/saved-views?entity_type=deals",
        headers=_auth(other_token),
    )
    assert other_list.status_code == 200
    assert all(v["id"] != view_id for v in other_list.json()["items"])

    client.delete(f"/api/v1/saved-views/{view_id}", headers=_auth(admin_token))
