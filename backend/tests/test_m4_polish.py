"""Milestone 4: duplicates, merge, CSV, sales reports."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_duplicate_detection_and_merge_never_deletes(
    client: TestClient,
    admin_token: str,
    other_token: str,
) -> None:
    # Create a deliberate email duplicate pair
    a = client.post(
        "/api/v1/contacts",
        headers=_auth(admin_token),
        json={
            "first_name": "Dup",
            "last_name": "Alpha",
            "email": "dup.merge@example.com",
            "phone": "+1-555-7001",
        },
    )
    assert a.status_code == 201, a.text
    primary_id = a.json()["id"]

    b = client.post(
        "/api/v1/contacts",
        headers=_auth(admin_token),
        json={
            "first_name": "Dup",
            "last_name": "Beta",
            "email": "DUP.merge@example.com",  # same email, different casing
            "phone": "+1-555-7002",
            "title": "Keep title",
        },
    )
    assert b.status_code == 201, b.text
    secondary_id = b.json()["id"]

    # Attach a lead to secondary so merge reassigns
    lead = client.post(
        "/api/v1/leads",
        headers=_auth(admin_token),
        json={"title": "Lead for merge", "contact_id": secondary_id},
    )
    assert lead.status_code == 201, lead.text
    lead_id = lead.json()["id"]

    dups = client.get("/api/v1/contacts/duplicates", headers=_auth(admin_token))
    assert dups.status_code == 200, dups.text
    groups = dups.json()["groups"]
    assert any(
        g["match_on"] == "email"
        and "dup.merge@example.com" in g["match_value"]
        and len(g["contacts"]) >= 2
        for g in groups
    )

    # Other org cannot see these contacts in merge
    forbidden = client.post(
        "/api/v1/contacts/merge",
        headers=_auth(other_token),
        json={"primary_id": primary_id, "secondary_id": secondary_id},
    )
    assert forbidden.status_code == 404

    merged = client.post(
        "/api/v1/contacts/merge",
        headers=_auth(admin_token),
        json={
            "primary_id": primary_id,
            "secondary_id": secondary_id,
            "fill_empty_from_secondary": True,
        },
    )
    assert merged.status_code == 200, merged.text
    body = merged.json()
    assert body["secondary"]["archived"] is True
    assert body["primary"]["title"] == "Keep title"
    assert body["reassigned"]["leads"] >= 1
    assert "archived" in body["message"].lower()
    assert "nothing was deleted" in body["message"].lower()

    # Secondary still exists (archived), not hard-deleted
    secondary = client.get(
        f"/api/v1/contacts/{secondary_id}",
        headers=_auth(admin_token),
    )
    assert secondary.status_code == 200
    assert secondary.json()["archived"] is True

    # Lead reassigned to primary
    lead_get = client.get(f"/api/v1/leads/{lead_id}", headers=_auth(admin_token))
    assert lead_get.status_code == 200
    assert lead_get.json()["contact_id"] == primary_id


def test_contacts_csv_export_import(
    client: TestClient,
    admin_token: str,
) -> None:
    exported = client.get("/api/v1/contacts/export", headers=_auth(admin_token))
    assert exported.status_code == 200
    assert "text/csv" in exported.headers.get("content-type", "")
    assert "first_name" in exported.text

    csv_body = (
        "first_name,last_name,email,phone,title,notes\n"
        "Csv,Import,csv.import@example.com,+1-555-8800,Buyer,From CSV\n"
        ",MissingLast,,,,\n"
    )
    imported = client.post(
        "/api/v1/contacts/import",
        headers=_auth(admin_token),
        files={"file": ("contacts.csv", csv_body, "text/csv")},
    )
    assert imported.status_code == 200, imported.text
    result = imported.json()
    assert result["created"] == 1
    assert result["skipped"] == 1
    assert len(result["created_ids"]) == 1

    listed = client.get(
        "/api/v1/contacts",
        headers=_auth(admin_token),
        params={"search": "csv.import@example.com"},
    )
    assert listed.status_code == 200
    assert listed.json()["total"] >= 1


def test_leads_csv_export_import(client: TestClient, admin_token: str) -> None:
    exported = client.get("/api/v1/leads/export", headers=_auth(admin_token))
    assert exported.status_code == 200
    assert "title" in exported.text

    csv_body = "title,status,notes\nCSV Lead Import,new,Imported lead\n"
    imported = client.post(
        "/api/v1/leads/import",
        headers=_auth(admin_token),
        files={"file": ("leads.csv", csv_body, "text/csv")},
    )
    assert imported.status_code == 200, imported.text
    assert imported.json()["created"] == 1

    listed = client.get(
        "/api/v1/leads",
        headers=_auth(admin_token),
        params={"search": "CSV Lead Import"},
    )
    assert listed.status_code == 200
    assert listed.json()["total"] >= 1


def test_sales_reports_stage_and_owner(
    client: TestClient,
    admin_token: str,
    other_token: str,
) -> None:
    res = client.get("/api/v1/reports/sales", headers=_auth(admin_token))
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["pipeline_id"] is not None
    assert len(body["stage_conversion"]) >= 1
    assert "open_pipeline_value" in body
    assert "pipeline_by_owner" in body
    assert isinstance(body["pipeline_by_owner"], list)

    # Other tenant gets its own (empty/isolated) report, not Acme deals
    other = client.get("/api/v1/reports/sales", headers=_auth(other_token))
    assert other.status_code == 200
    other_body = other.json()
    assert other_body["organization_id"] != body["organization_id"]
