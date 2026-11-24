BASE = "/api/v1/links"
TARGET = "https://www.example.com/some/long/path"


def test_create_link_returns_short_url(client):
    resp = client.post(BASE, json={"target_url": TARGET})
    assert resp.status_code == 201
    data = resp.json()
    assert data["target_url"] == TARGET
    assert data["clicks"] == 0
    assert len(data["code"]) >= 3
    assert data["short_url"].endswith(f"/r/{data['code']}")


def test_create_link_with_custom_code(client):
    resp = client.post(BASE, json={"target_url": TARGET, "custom_code": "my-link"})
    assert resp.status_code == 201
    assert resp.json()["code"] == "my-link"


def test_duplicate_custom_code_returns_409(client):
    client.post(BASE, json={"target_url": TARGET, "custom_code": "dup"})
    resp = client.post(BASE, json={"target_url": TARGET, "custom_code": "dup"})
    assert resp.status_code == 409


def test_invalid_url_returns_422(client):
    resp = client.post(BASE, json={"target_url": "not-a-url"})
    assert resp.status_code == 422


def test_redirect_and_click_count(client):
    code = client.post(BASE, json={"target_url": TARGET}).json()["code"]

    resp = client.get(f"/r/{code}", follow_redirects=False)
    assert resp.status_code == 307
    assert resp.headers["location"] == TARGET

    info = client.get(f"{BASE}/{code}").json()
    assert info["clicks"] == 1


def test_redirect_missing_code_returns_404(client):
    assert client.get("/r/nope", follow_redirects=False).status_code == 404


def test_list_is_paginated(client):
    client.post(BASE, json={"target_url": TARGET})
    client.post(BASE, json={"target_url": TARGET})
    page = client.get(BASE).json()
    assert page["total"] == 2
    assert len(page["items"]) == 2
    assert page["skip"] == 0


def test_delete_link(client):
    code = client.post(BASE, json={"target_url": TARGET}).json()["code"]
    assert client.delete(f"{BASE}/{code}").status_code == 204
    assert client.get(f"{BASE}/{code}").status_code == 404


def test_blocks_internal_url(client):
    resp = client.post(BASE, json={"target_url": "http://localhost:8000/admin"})
    assert resp.status_code == 422
    resp = client.post(BASE, json={"target_url": "http://169.254.169.254/latest"})
    assert resp.status_code == 422


def test_deactivated_link_returns_404_on_redirect(client):
    code = client.post(BASE, json={"target_url": TARGET}).json()["code"]
    patched = client.patch(f"{BASE}/{code}", json={"is_active": False})
    assert patched.status_code == 200
    assert patched.json()["is_active"] is False
    assert client.get(f"/r/{code}", follow_redirects=False).status_code == 404


def test_expired_link_returns_410(client):
    code = client.post(BASE, json={"target_url": TARGET}).json()["code"]
    # Force expiry into the past via PATCH.
    client.patch(f"{BASE}/{code}", json={"expires_at": "2000-01-01T00:00:00Z"})
    info = client.get(f"{BASE}/{code}").json()
    assert info["is_expired"] is True
    assert client.get(f"/r/{code}", follow_redirects=False).status_code == 410


def test_create_with_past_expiry_rejected(client):
    resp = client.post(
        BASE, json={"target_url": TARGET, "expires_at": "2000-01-01T00:00:00Z"}
    )
    assert resp.status_code == 422
