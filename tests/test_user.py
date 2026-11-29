from tests.conftest import register_and_login, make_admin

def test_register_and_duplicate(client):
    body = {"email": "a@example.com", "password": "password123"}
    assert client.post("/users/register", json=body).status_code == 201
    assert client.post("/users/register", json=body).status_code == 400

def test_short_password_rejected(client):
    r = client.post("/users/register", json={"email": "a@example.com", "password": "123"})
    assert r.status_code == 422

def test_login_wrong_password(client):
    client.post("/users/register", json={"email": "a@example.com", "password": "password123"})
    r = client.post("/users/login", data={"username": "a@example.com", "password": "wrong"})
    assert r.status_code == 401

def test_me_requires_token(client):
    assert client.get("/users/me").status_code == 401
    assert client.get("/users/me", headers={"Authorization": "Bearer fake"}).status_code == 401

def test_me_returns_profile(client):
    h = register_and_login(client, "a@example.com")
    r = client.get("/users/me", headers=h)
    assert r.status_code == 200 and r.json()["role"] == "user"

def test_change_role_only_admin(client, db_session):
    user_h = register_and_login(client, "u@example.com")
    register_and_login(client, "adm@example.com")
    make_admin(db_session, "adm@example.com")
    admin_h = register_and_login(client, "adm@example.com")

    assert client.patch("/users/1/role", json={"role": "admin"}, headers=user_h).status_code == 403
    r = client.patch("/users/1/role", json={"role": "admin"}, headers=admin_h)
    assert r.status_code == 200 and r.json()["role"] == "admin"