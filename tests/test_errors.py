def test_not_found_uses_error_shape(client):
    resp = client.get("/api/v1/items/999999")
    assert resp.status_code == 404
    body = resp.json()
    assert body["error"]["code"] == 404
    assert body["error"]["message"] == "Item not found"


def test_unknown_route_uses_error_shape(client):
    resp = client.get("/no-such-path")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == 404


def test_validation_error_shape(client):
    resp = client.post("/api/v1/items", json={"name": ""})
    assert resp.status_code == 422
    body = resp.json()
    assert body["error"]["code"] == 422
    assert body["error"]["message"] == "Validation error"
    # original field-level errors are preserved under detail
    assert isinstance(body["error"]["detail"], list)
