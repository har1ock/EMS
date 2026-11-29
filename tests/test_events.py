from tests.conftest import register_and_login, make_admin

EVENT = {"title": "Meetup", "description": "x", "date": "2099-01-01T10:00:00Z", "location": "Rivne"}

def test_create_and_get(client):
    h = register_and_login(client, "a@example.com")
    r = client.post("/events/", json=EVENT, headers=h)
    assert r.status_code == 201
    assert client.get(f"/events/{r.json()['id']}", headers=h).status_code == 200

def test_past_date_rejected(client):
    h = register_and_login(client, "a@example.com")
    r = client.post("/events/", json={**EVENT, "date": "2000-01-01T10:00:00Z"}, headers=h)
    assert r.status_code == 422

def test_only_owner_can_update(client):
    owner = register_and_login(client, "o@example.com")
    other = register_and_login(client, "x@example.com")
    eid = client.post("/events/", json=EVENT, headers=owner).json()["id"]
    assert client.put(f"/events/{eid}", json={"title": "New"}, headers=other).status_code == 403
    assert client.put(f"/events/{eid}", json={"title": "New"}, headers=owner).status_code == 200

def test_delete_requires_admin(client, db_session):
    h = register_and_login(client, "u@example.com")
    eid = client.post("/events/", json=EVENT, headers=h).json()["id"]
    assert client.delete(f"/events/{eid}", headers=h).status_code == 403

    register_and_login(client, "adm@example.com")
    make_admin(db_session, "adm@example.com")
    admin_h = register_and_login(client, "adm@example.com")
    assert client.delete(f"/events/{eid}", headers=admin_h).status_code == 204
    assert client.get(f"/events/{eid}", headers=h).status_code == 404

def test_list_filter_and_cache_invalidation(client):
    h = register_and_login(client, "a@example.com")
    assert client.get("/events/", headers=h).json() == []       # кешується
    client.post("/events/", json=EVENT, headers=h)              # скидає кеш
    assert len(client.get("/events/", headers=h).json()) == 1
    assert len(client.get("/events/?location=riv", headers=h).json()) == 1
    assert client.get("/events/?location=Kyiv", headers=h).json() == []