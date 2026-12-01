def test_register_login_me_logout(client):
    r = client.post("/api/auth/register", json={"name": "Ana", "email": "Ana@Example.com", "password": "secret123"})
    assert r.status_code == 201
    assert r.json()["email"] == "ana@example.com"

    assert client.get("/api/auth/me").json()["name"] == "Ana"

    client.post("/api/auth/logout")
    client.cookies.clear()
    assert client.get("/api/auth/me").status_code == 401

    r = client.post("/api/auth/login", json={"email": "ana@example.com", "password": "secret123"})
    assert r.status_code == 200
    assert client.get("/api/auth/me").status_code == 200


def test_duplicate_email_and_wrong_password(client):
    body = {"name": "A", "email": "a@b.co", "password": "secret123"}
    assert client.post("/api/auth/register", json=body).status_code == 201
    assert client.post("/api/auth/register", json=body).status_code == 409
    r = client.post("/api/auth/login", json={"email": "a@b.co", "password": "wrong-pass"})
    assert r.status_code == 401


def test_short_password_rejected(client):
    r = client.post("/api/auth/register", json={"name": "A", "email": "a@b.co", "password": "123"})
    assert r.status_code == 422


def test_protected_routes_need_login(client):
    for path in ("/api/keys", "/api/channels", "/api/dashboard"):
        assert client.get(path).status_code == 401


def test_bad_session_cookie_is_deleted_on_401(client):
    client.cookies.set("yta_session", "not-a-real-token")
    r = client.get("/api/auth/me")
    assert r.status_code == 401
    set_cookie = r.headers.get("set-cookie", "")
    assert "yta_session=" in set_cookie and "Max-Age=0" in set_cookie  # stale cookie removed -> no redirect loop


def test_no_cookie_401_does_not_set_cookie(client):
    r = client.get("/api/auth/me")
    assert r.status_code == 401 and "set-cookie" not in r.headers
