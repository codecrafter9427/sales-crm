"""M6 Insights connector — env token / API key / JWT auth + read-only."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.core.rate_limit import reset_rate_limits


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(autouse=True)
def _clear_limits() -> None:
    reset_rate_limits()


def test_connector_health_with_manager_jwt(
    client: TestClient,
    manager_token: str,
) -> None:
    res = client.get(
        "/api/v1/connectors/insights/v1/health",
        headers=_auth(manager_token),
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "sales-crm"
    assert body["api_version"] == "insights.v1"
    assert body["organization_id"]


def test_connector_summary_and_slices(
    client: TestClient,
    admin_token: str,
) -> None:
    summary = client.get(
        "/api/v1/connectors/insights/v1/summary",
        headers=_auth(admin_token),
    )
    assert summary.status_code == 200, summary.text
    body = summary.json()
    assert "open_pipeline_value" in body
    assert "won_total" in body
    assert "overdue_task_count" in body

    stage = client.get(
        "/api/v1/connectors/insights/v1/pipeline-by-stage",
        headers=_auth(admin_token),
    )
    assert stage.status_code == 200
    source = client.get(
        "/api/v1/connectors/insights/v1/source-conversion",
        headers=_auth(admin_token),
    )
    assert source.status_code == 200
    reasons = client.get(
        "/api/v1/connectors/insights/v1/won-lost-reasons",
        headers=_auth(admin_token),
    )
    assert reasons.status_code == 200


def test_rep_jwt_forbidden_on_connector(
    client: TestClient,
    rep_token: str,
) -> None:
    res = client.get(
        "/api/v1/connectors/insights/v1/health",
        headers=_auth(rep_token),
    )
    assert res.status_code == 403


def test_connector_api_key_lifecycle(
    client: TestClient,
    admin_token: str,
    other_token: str,
) -> None:
    created = client.post(
        "/api/v1/settings/connector-keys",
        headers=_auth(admin_token),
        json={"name": "Insights M6"},
    )
    assert created.status_code == 201, created.text
    raw = created.json()["api_key"]
    key_id = created.json()["id"]
    assert raw.startswith("scrm_")

    health = client.get(
        "/api/v1/connectors/insights/v1/health",
        headers=_auth(raw),
    )
    assert health.status_code == 200, health.text
    org = health.json()["organization_id"]

    # Key is bound to minting org — summary matches
    summary = client.get(
        "/api/v1/connectors/insights/v1/summary",
        headers=_auth(raw),
    )
    assert summary.status_code == 200
    assert summary.json()["organization_id"] == org

    # Other org admin JWT cannot use this key's org data via that key (key works);
    # revoked key fails:
    revoked = client.post(
        f"/api/v1/settings/connector-keys/{key_id}/revoke",
        headers=_auth(admin_token),
    )
    assert revoked.status_code == 200
    dead = client.get(
        "/api/v1/connectors/insights/v1/health",
        headers=_auth(raw),
    )
    assert dead.status_code == 401

    # Other org cannot revoke Acme key
    other_create = client.post(
        "/api/v1/settings/connector-keys",
        headers=_auth(other_token),
        json={"name": "Other Insights"},
    )
    assert other_create.status_code == 201
    other_key_id = other_create.json()["id"]
    cross = client.post(
        f"/api/v1/settings/connector-keys/{other_key_id}/revoke",
        headers=_auth(admin_token),
    )
    assert cross.status_code == 404


def test_env_connector_token(
    client: TestClient,
    admin_token: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.core import config

    me = client.get("/api/v1/auth/me", headers=_auth(admin_token)).json()
    org_id = me["organization_id"]
    monkeypatch.setenv("INSIGHTS_CONNECTOR_TOKEN", "env-test-connector-token-m6")
    monkeypatch.setenv("INSIGHTS_CONNECTOR_ORG_ID", org_id)
    config.get_settings.cache_clear()
    reset_rate_limits()

    res = client.get(
        "/api/v1/connectors/insights/v1/health",
        headers=_auth("env-test-connector-token-m6"),
    )
    config.get_settings.cache_clear()
    assert res.status_code == 200, res.text
    assert res.json()["organization_id"] == org_id
