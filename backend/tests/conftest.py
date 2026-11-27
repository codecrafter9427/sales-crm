"""Pytest fixtures for Sales CRM smoke tests."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="session")
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def admin_token(client: TestClient) -> str:
    res = client.post(
        "/api/v1/auth/demo-login",
        json={"email": "demo@salescrm.local", "password": "demo"},
    )
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


@pytest.fixture
def other_token(client: TestClient) -> str:
    res = client.post(
        "/api/v1/auth/demo-login",
        json={"email": "other@salescrm.local", "password": "demo"},
    )
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


@pytest.fixture
def manager_token(client: TestClient) -> str:
    res = client.post(
        "/api/v1/auth/demo-login",
        json={"email": "manager@salescrm.local", "password": "demo"},
    )
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


@pytest.fixture
def rep_token(client: TestClient) -> str:
    res = client.post(
        "/api/v1/auth/demo-login",
        json={"email": "rep@salescrm.local", "password": "demo"},
    )
    assert res.status_code == 200, res.text
    return res.json()["access_token"]
