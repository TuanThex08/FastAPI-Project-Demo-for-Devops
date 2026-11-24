BASE = "/api/v1/items"


def test_create_and_get_item(client):
    resp = client.post(BASE, json={"name": "Widget", "price": 9.99})
    assert resp.status_code == 201
    created = resp.json()
    assert created["name"] == "Widget"
    assert created["id"] > 0

    resp = client.get(f"{BASE}/{created['id']}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "Widget"


def test_list_items(client):
    client.post(BASE, json={"name": "A"})
    client.post(BASE, json={"name": "B"})
    resp = client.get(BASE)
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_update_item(client):
    item_id = client.post(BASE, json={"name": "Old"}).json()["id"]
    resp = client.put(f"{BASE}/{item_id}", json={"name": "New", "price": 5})
    assert resp.status_code == 200
    assert resp.json()["name"] == "New"
    assert resp.json()["price"] == 5


def test_delete_item(client):
    item_id = client.post(BASE, json={"name": "Temp"}).json()["id"]
    assert client.delete(f"{BASE}/{item_id}").status_code == 204
    assert client.get(f"{BASE}/{item_id}").status_code == 404


def test_get_missing_item_returns_404(client):
    assert client.get(f"{BASE}/9999").status_code == 404


def test_create_item_validation_error(client):
    # empty name violates min_length=1
    resp = client.post(BASE, json={"name": ""})
    assert resp.status_code == 422
