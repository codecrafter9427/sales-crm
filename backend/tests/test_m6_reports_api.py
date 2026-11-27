"""M6 reports API — auth, org/rep scoping, CSV export."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_sales_report_includes_source_and_reasons(
    client: TestClient,
    admin_token: str,
) -> None:
    res = client.get("/api/v1/reports/sales", headers=_auth(admin_token))
    assert res.status_code == 200, res.text
    body = res.json()
    assert "source_conversion" in body
    assert "won_lost_reasons" in body
    assert isinstance(body["source_conversion"], list)
    assert len(body["source_conversion"]) >= 1
    assert "lead_conversion_rate" in body


def test_source_conversion_endpoint(client: TestClient, admin_token: str) -> None:
    res = client.get(
        "/api/v1/reports/source-conversion", headers=_auth(admin_token)
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["total_leads"] >= 1
    assert isinstance(body["source_conversion"], list)


def test_won_lost_reasons_endpoint(client: TestClient, admin_token: str) -> None:
    res = client.get(
        "/api/v1/reports/won-lost-reasons", headers=_auth(admin_token)
    )
    assert res.status_code == 200, res.text
    assert isinstance(res.json()["won_lost_reasons"], list)


def test_reports_require_auth(client: TestClient) -> None:
    assert client.get("/api/v1/reports/sales").status_code == 401


def test_reports_org_isolation(
    client: TestClient,
    admin_token: str,
    other_token: str,
) -> None:
    acme = client.get("/api/v1/reports/sales", headers=_auth(admin_token))
    other = client.get("/api/v1/reports/sales", headers=_auth(other_token))
    assert acme.status_code == 200
    assert other.status_code == 200
    assert acme.json()["organization_id"] != other.json()["organization_id"]


def test_rep_scoping_on_reports(
    client: TestClient,
    admin_token: str,
    rep_token: str,
) -> None:
    admin = client.get("/api/v1/reports/sales", headers=_auth(admin_token)).json()
    rep = client.get("/api/v1/reports/sales", headers=_auth(rep_token)).json()
    admin_deals = sum(r["deal_count"] for r in admin["stage_conversion"])
    rep_deals = sum(r["deal_count"] for r in rep["stage_conversion"])
    assert rep_deals <= admin_deals
    admin_leads = sum(r["lead_count"] for r in admin["source_conversion"])
    rep_leads = sum(r["lead_count"] for r in rep["source_conversion"])
    assert rep_leads <= admin_leads


def test_csv_export(client: TestClient, admin_token: str) -> None:
    for slice_name in ("stage", "owner", "source", "won_lost"):
        res = client.get(
            f"/api/v1/reports/sales/export.csv?slice={slice_name}",
            headers=_auth(admin_token),
        )
        assert res.status_code == 200, res.text
        assert "text/csv" in res.headers.get("content-type", "")
        assert len(res.text.splitlines()) >= 1
