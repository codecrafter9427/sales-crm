"""M6 hardening — password policy, rate limit, refresh, production guards."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.rate_limit import reset_rate_limits


@pytest.fixture(autouse=True)
def _clear_limits() -> None:
    reset_rate_limits()


def test_short_password_rejected_when_not_demo(client: TestClient) -> None:
    res = client.post(
        "/api/v1/auth/demo-login",
        json={"email": "demo@salescrm.local", "password": "short"},
    )
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "password_too_short"


def test_demo_password_still_allowed(client: TestClient) -> None:
    res = client.post(
        "/api/v1/auth/demo-login",
        json={"email": "demo@salescrm.local", "password": "demo"},
    )
    assert res.status_code == 200
    assert "expires_in" in res.json()


def test_login_rate_limit(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core import config

    monkeypatch.setenv("LOGIN_RATE_LIMIT", "3")
    monkeypatch.setenv("LOGIN_RATE_WINDOW_SECONDS", "60")
    config.get_settings.cache_clear()
    reset_rate_limits()

    # Wrong password still counts toward limit
    codes = []
    for _ in range(5):
        res = client.post(
            "/api/v1/auth/demo-login",
            json={"email": "demo@salescrm.local", "password": "wrong-password-xx"},
        )
        codes.append(res.status_code)

    config.get_settings.cache_clear()
    assert 429 in codes


def test_refresh_issues_new_token(client: TestClient, admin_token: str) -> None:
    res = client.post(
        "/api/v1/auth/refresh",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["access_token"]
    assert body["expires_in"] > 0

    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert me.status_code == 200


def test_health_version_and_ready(client: TestClient) -> None:
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["version"] == "0.7.0-m7"

    ready = client.get("/health/ready")
    assert ready.status_code == 200
    assert ready.json()["database"] == "ok"


def test_production_settings_reject_default_secret() -> None:
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        Settings(
            app_env="production",
            debug=False,
            allow_demo_login=False,
            secret_key="change-me-local-dev-only-use-32plus-chars",
        ).assert_production_safe()
