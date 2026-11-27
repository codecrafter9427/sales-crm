"""Smoke tests: /health, demo auth, org scoping."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health(client: TestClient) -> None:
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "sales-crm"


def test_demo_login_invalid(client: TestClient) -> None:
    res = client.post(
        "/api/v1/auth/demo-login",
        json={"email": "demo@salescrm.local", "password": "wrong-password"},
    )
    assert res.status_code == 401
    body = res.json()
    assert body["error"]["code"] == "invalid_credentials"


def test_demo_login_admin_and_me(client: TestClient, admin_token: str) -> None:
    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert me.status_code == 200
    body = me.json()
    assert body["email"] == "demo@salescrm.local"
    assert body["role"] == "admin"
    assert body["organization_name"]


def test_second_role_manager(client: TestClient, manager_token: str) -> None:
    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {manager_token}"},
    )
    assert me.status_code == 200
    assert me.json()["role"] == "sales_manager"


def test_contacts_require_auth(client: TestClient) -> None:
    res = client.get("/api/v1/contacts")
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "unauthorized"


def test_contacts_org_scoped(
    client: TestClient,
    admin_token: str,
    other_token: str,
) -> None:
    acme = client.get(
        "/api/v1/contacts",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert acme.status_code == 200
    acme_body = acme.json()
    assert acme_body["total"] >= 25
    acme_org = acme_body["organization_id"]
    assert all(item["organization_id"] == acme_org for item in acme_body["items"])

    other = client.get(
        "/api/v1/contacts",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert other.status_code == 200
    other_body = other.json()
    assert other_body["organization_id"] != acme_org
    assert other_body["total"] >= 1
    # Isolation: no Acme contact ids appear in other tenant
    acme_ids = {item["id"] for item in acme_body["items"]}
    other_ids = {item["id"] for item in other_body["items"]}
    assert acme_ids.isdisjoint(other_ids)


def test_cross_tenant_contact_get_hidden(
    client: TestClient,
    admin_token: str,
    other_token: str,
) -> None:
    other_list = client.get(
        "/api/v1/contacts",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert other_list.status_code == 200
    other_id = other_list.json()["items"][0]["id"]

    # Acme admin must not read other-tenant contact
    res = client.get(
        f"/api/v1/contacts/{other_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "not_found"
