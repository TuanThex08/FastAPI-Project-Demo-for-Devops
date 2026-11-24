import pytest
from fastapi.testclient import TestClient

from app.main import app

LINKS = "/api/v1/links"
TARGET = "https://www.example.com/page"


def test_missing_api_key_returns_401(client):
    resp = client.get(LINKS, headers={"X-API-Key": ""})
    assert resp.status_code == 401
    assert resp.headers["www-authenticate"] == "API-Key"
    assert resp.json()["error"]["message"] == "Invalid or missing API key"


def test_wrong_api_key_returns_401(client):
    resp = client.post(
        LINKS, json={"target_url": TARGET}, headers={"X-API-Key": "nope"}
    )
    assert resp.status_code == 401


def test_items_api_also_protected(client):
    assert client.get("/api/v1/items", headers={"X-API-Key": "nope"}).status_code == 401


def test_redirect_is_public(client):
    code = client.post(LINKS, json={"target_url": TARGET}).json()["code"]
    resp = client.get(f"/r/{code}", headers={"X-API-Key": ""}, follow_redirects=False)
    assert resp.status_code == 307


def test_public_endpoints_need_no_key(client):
    no_key = {"X-API-Key": ""}
    assert client.get("/healthz", headers=no_key).status_code == 200
    assert client.get("/", headers=no_key).status_code == 200


def test_startup_refuses_without_key_outside_dev(test_settings, monkeypatch):
    monkeypatch.setattr(test_settings, "api_key", "")
    monkeypatch.setattr(test_settings, "environment", "production")
    with pytest.raises(RuntimeError, match="API_KEY must be set"):
        with TestClient(app):
            pass


def test_auth_disabled_when_key_empty(client, test_settings, monkeypatch):
    monkeypatch.setattr(test_settings, "api_key", "")
    assert client.get(LINKS, headers={"X-API-Key": ""}).status_code == 200
