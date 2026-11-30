from backend.db import SessionLocal
from backend.models import ApiKey
from backend.security import decrypt_secret, encrypt_secret, mask_secret

SECRET = "AIzaSyFAKE-1234567890-abcdefXYZ"


def test_encryption_roundtrip_and_isolation():
    token = encrypt_secret(1, SECRET)
    assert SECRET not in token
    assert decrypt_secret(1, token) == SECRET
    # Another user's derived key can't decrypt it
    try:
        decrypt_secret(2, token)
        assert False, "should not decrypt with another user's key"
    except ValueError:
        pass


def test_mask():
    assert mask_secret(SECRET) == "AIza••••fXYZ"


def test_key_is_stored_encrypted_and_never_returned(auth_client):
    r = auth_client.post("/api/keys", json={"provider": "gemini", "key": SECRET, "label": "main"})
    assert r.status_code == 201
    body = r.json()
    assert SECRET not in str(body)
    assert body["hint"] == "AIza••••fXYZ"

    listing = auth_client.get("/api/keys").json()
    assert SECRET not in str(listing)

    with SessionLocal() as db:
        row = db.query(ApiKey).one()
        assert SECRET not in row.encrypted_key


def test_unknown_provider_rejected(auth_client):
    assert auth_client.post("/api/keys", json={"provider": "nope", "key": SECRET}).status_code == 400


def test_users_cannot_touch_each_others_keys(client):
    client.post("/api/auth/register", json={"name": "A", "email": "a@x.co", "password": "password1"})
    key_id = client.post("/api/keys", json={"provider": "groq", "key": SECRET}).json()["id"]
    client.cookies.clear()
    client.post("/api/auth/register", json={"name": "B", "email": "b@x.co", "password": "password1"})
    assert client.get("/api/keys").json() == []
    assert client.delete(f"/api/keys/{key_id}").status_code == 404
    assert client.patch(f"/api/keys/{key_id}", json={"label": "hacked"}).status_code == 404
