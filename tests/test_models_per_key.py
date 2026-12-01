"""Several models per API key: editing, validation, and per-model fallback."""
import pytest

from backend.db import SessionLocal
from backend.models import ApiKey, User
from backend.routers import keys as keys_router
from backend.security import encrypt_secret, mask_secret
from backend.services.errors import ProviderError
from backend.services.router import run_with_fallback


def make(db, specs):
    user = User(name="u", email="m@x.co", password_hash="x")
    db.add(user)
    db.commit()
    for provider, models, prio in specs:
        db.add(ApiKey(user_id=user.id, provider=provider, encrypted_key=encrypt_secret(user.id, "k-" + provider),
                      key_hint=mask_secret("k-" + provider + "xxxx"), priority=prio, models=models))
    db.commit()
    return user


def test_tries_next_model_on_same_key_before_next_key():
    db = SessionLocal()
    user = make(db, [("gemini", ["gemini-2.5-pro", "gemini-2.5-flash"], 1), ("groq", None, 2)])
    calls = []

    def task(provider, key, model):
        calls.append((provider, model))
        if model == "gemini-2.5-pro":
            raise ProviderError("quota", "daily limit for this model")
        return "ok"

    result, key = run_with_fallback(db, user, "text", task, per_model=True)
    assert result == "ok" and key.provider == "gemini" and key.last_model == "gemini-2.5-flash"
    assert calls == [("gemini", "gemini-2.5-pro"), ("gemini", "gemini-2.5-flash")]
    assert key.status == "active"  # one model worked, so the key is healthy


def test_moves_to_next_key_when_all_models_fail():
    db = SessionLocal()
    user = make(db, [("gemini", ["a", "b"], 1), ("groq", ["llama"], 2)])
    calls = []

    def task(provider, key, model):
        calls.append(model)
        if provider == "gemini":
            raise ProviderError("rate_limit", "429")
        return "ok"

    _, key = run_with_fallback(db, user, "text", task, per_model=True)
    assert calls == ["a", "b", "llama"] and key.provider == "groq"
    gemini = db.query(ApiKey).filter_by(provider="gemini").one()
    assert gemini.status == "rate_limited"


def test_invalid_key_skips_its_other_models():
    db = SessionLocal()
    user = make(db, [("openai", ["m1", "m2", "m3"], 1), ("groq", None, 2)])
    calls = []

    def task(provider, key, model):
        calls.append((provider, model))
        if provider == "openai":
            raise ProviderError("invalid", "401")
        return "ok"

    run_with_fallback(db, user, "text", task, per_model=True)
    assert calls == [("openai", "m1"), ("groq", None)]  # None = provider default model


def test_set_and_edit_models(auth_client):
    r = auth_client.post("/api/keys", json={"provider": "gemini", "key": "AIzaFAKEFAKEFAKE",
                                            "models": ["gemini-2.5-flash", " gemini-2.5-flash ", "gemini-2.0-flash"]})
    k = r.json()
    assert k["models"] == ["gemini-2.5-flash", "gemini-2.0-flash"]  # trimmed + de-duplicated
    assert k["default_model"]
    k = auth_client.patch(f"/api/keys/{k['id']}", json={"models": ["gemini-2.0-flash", "gemini-2.5-pro"]}).json()
    assert k["models"] == ["gemini-2.0-flash", "gemini-2.5-pro"]
    k = auth_client.patch(f"/api/keys/{k['id']}", json={"models": []}).json()
    assert k["models"] == []  # back to provider default


@pytest.mark.parametrize("bad", [["has space"], ["x" * 200], [f"m{i}" for i in range(11)]])
def test_model_validation(auth_client, bad):
    r = auth_client.post("/api/keys", json={"provider": "groq", "key": "gsk_FAKEFAKEFAKE", "models": bad})
    assert r.status_code == 422


def test_models_not_allowed_on_youtube_keys(auth_client):
    k = auth_client.post("/api/keys", json={"provider": "youtube", "key": "AIzaFAKEFAKEFAKE"}).json()
    assert auth_client.patch(f"/api/keys/{k['id']}", json={"models": ["x"]}).status_code == 400


def test_key_test_reports_each_model(auth_client, monkeypatch):
    k = auth_client.post("/api/keys", json={"provider": "groq", "key": "gsk_FAKEFAKEFAKE",
                                            "models": ["good-model", "gone-model"]}).json()

    def fake(provider, key, prompt, system="", json_mode=False, model=None):
        if model == "gone-model":
            raise ProviderError("bad_request", "model not found")
        return "ok"

    monkeypatch.setattr(keys_router, "generate_text", fake)
    r = auth_client.post(f"/api/keys/{k['id']}/test").json()
    assert r["ok"] is True
    assert [m["ok"] for m in r["models"]] == [True, False]


def test_list_models_endpoint(auth_client, monkeypatch):
    k = auth_client.post("/api/keys", json={"provider": "groq", "key": "gsk_FAKEFAKEFAKE"}).json()
    monkeypatch.setattr(keys_router, "list_models", lambda p, key: ["llama-3.1-8b-instant", "llama-3.3-70b-versatile"])
    assert auth_client.get(f"/api/keys/{k['id']}/models").json()["models"][0] == "llama-3.1-8b-instant"


def test_changing_models_clears_rate_limit_cooldown(auth_client):
    from datetime import datetime, timedelta, timezone
    k = auth_client.post("/api/keys", json={"provider": "groq", "key": "gsk_FAKEFAKEFAKE", "models": ["a"]}).json()
    with SessionLocal() as db:
        row = db.get(ApiKey, k["id"])
        row.status, row.cooldown_until = "rate_limited", datetime.now(timezone.utc) + timedelta(hours=5)
        db.commit()
    assert auth_client.get("/api/keys").json()[0]["available"] is False
    k = auth_client.patch(f"/api/keys/{k['id']}", json={"models": ["a", "b"]}).json()
    assert k["available"] is True and k["status"] == "untested"


# --- Editing the key itself ----------------------------------------------------------------

def test_replace_key_resets_status_and_never_returns_it(auth_client):
    k = auth_client.post("/api/keys", json={"provider": "groq", "key": "gsk_OLDOLDOLDOLD"}).json()
    with SessionLocal() as db:
        row = db.get(ApiKey, k["id"])
        row.status, row.last_error = "invalid", "HTTP 401"
        db.commit()
    out = auth_client.patch(f"/api/keys/{k['id']}", json={"key": "gsk_NEWNEWNEWNEW1234"}).json()
    assert out["status"] == "untested" and out["last_error"] is None
    assert out["hint"].endswith("1234") and "NEWNEWNEW" not in str(out)
    with SessionLocal() as db:
        from backend.security import decrypt_secret
        row = db.get(ApiKey, k["id"])
        assert decrypt_secret(row.user_id, row.encrypted_key) == "gsk_NEWNEWNEWNEW1234"


def test_blank_key_keeps_current(auth_client):
    k = auth_client.post("/api/keys", json={"provider": "youtube", "key": "AIzaKEEPKEEPKEEP"}).json()
    out = auth_client.patch(f"/api/keys/{k['id']}", json={"key": "", "label": "renamed"}).json()
    assert out["hint"] == k["hint"] and out["label"] == "renamed"


def test_cloudflare_change_account_id_only(auth_client):
    acc1, acc2 = "a" * 32, "b" * 32
    k = auth_client.post("/api/keys", json={"provider": "cloudflare_ai", "key": f"{acc1}:tokSECRETVALUE"}).json()
    assert k["account_id"] == acc1 and "tokSECRET" not in str(k)
    out = auth_client.patch(f"/api/keys/{k['id']}", json={"account_id": acc2}).json()
    assert out["account_id"] == acc2
    with SessionLocal() as db:
        from backend.security import decrypt_secret
        row = db.get(ApiKey, k["id"])
        assert decrypt_secret(row.user_id, row.encrypted_key) == f"{acc2}:tokSECRETVALUE"  # token kept
    out = auth_client.patch(f"/api/keys/{k['id']}", json={"token": "newTOKEN999"}).json()
    with SessionLocal() as db:
        from backend.security import decrypt_secret
        row = db.get(ApiKey, k["id"])
        assert decrypt_secret(row.user_id, row.encrypted_key) == f"{acc2}:newTOKEN999"


def test_account_id_not_returned_for_other_providers(auth_client):
    k = auth_client.post("/api/keys", json={"provider": "groq", "key": "gsk_FAKEFAKEFAKE"}).json()
    assert k["account_id"] is None
