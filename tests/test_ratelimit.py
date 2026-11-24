LINKS = "/api/v1/links"
TARGET = "https://www.example.com/page"


def test_create_is_rate_limited(client, test_settings, monkeypatch):
    monkeypatch.setattr(test_settings, "rate_limit_create", "2/minute")

    for _ in range(2):
        assert client.post(LINKS, json={"target_url": TARGET}).status_code == 201

    resp = client.post(LINKS, json={"target_url": TARGET})
    assert resp.status_code == 429
    body = resp.json()["error"]
    assert body["message"] == "Too many requests"
    assert "2 per 1 minute" in body["detail"]


def test_redirect_is_rate_limited(client, test_settings, monkeypatch):
    monkeypatch.setattr(test_settings, "rate_limit_redirect", "3/minute")
    code = client.post(LINKS, json={"target_url": TARGET}).json()["code"]

    for _ in range(3):
        assert client.get(f"/r/{code}", follow_redirects=False).status_code == 307
    assert client.get(f"/r/{code}", follow_redirects=False).status_code == 429


def test_other_endpoints_not_limited(client, test_settings, monkeypatch):
    monkeypatch.setattr(test_settings, "rate_limit_create", "1/minute")
    for _ in range(5):
        assert client.get(LINKS).status_code == 200
