"""The auto-fallback router: if a key fails, the next one is used."""
import pytest

from backend.db import SessionLocal
from backend.models import ApiKey, User
from backend.security import encrypt_secret, mask_secret
from backend.services.errors import AllProvidersFailed, ProviderError
from backend.services.router import run_with_fallback


def make_user_with_keys(specs):
    db = SessionLocal()
    user = User(name="u", email="u@x.co", password_hash="x")
    db.add(user)
    db.commit()
    for provider, secret, priority in specs:
        db.add(ApiKey(user_id=user.id, provider=provider, encrypted_key=encrypt_secret(user.id, secret),
                      key_hint=mask_secret(secret), priority=priority))
    db.commit()
    return db, user


def test_falls_back_to_next_key_on_rate_limit():
    db, user = make_user_with_keys([("gemini", "key-one-xxxx", 1), ("groq", "key-two-xxxx", 2)])
    calls = []

    def task(provider, key):
        calls.append(provider)
        if provider == "gemini":
            raise ProviderError("rate_limit", "429")
        return "hello"

    result, used = run_with_fallback(db, user, "text", task)
    assert result == "hello" and used.provider == "groq"
    assert calls == ["gemini", "groq"]

    gemini = db.query(ApiKey).filter_by(provider="gemini").one()
    assert gemini.status == "rate_limited" and gemini.cooldown_until is not None

    # Second run skips the cooling-down key entirely
    calls.clear()
    run_with_fallback(db, user, "text", task)
    assert calls == ["groq"]


def test_invalid_key_is_marked_and_skipped():
    db, user = make_user_with_keys([("openai", "bad-key-xxxx", 1), ("groq", "good-key-xxx", 2)])

    def task(provider, key):
        if key == "bad-key-xxxx":
            raise ProviderError("invalid", "401")
        return "ok"

    run_with_fallback(db, user, "text", task)
    assert db.query(ApiKey).filter_by(provider="openai").one().status == "invalid"


def test_daily_limit_respected():
    db, user = make_user_with_keys([("gemini", "limited-xxxx", 1), ("groq", "backup-xxxxx", 2)])
    k = db.query(ApiKey).filter_by(provider="gemini").one()
    k.daily_limit = 1
    db.commit()
    used = [run_with_fallback(db, user, "text", lambda p, key: p)[1].provider for _ in range(3)]
    assert used == ["gemini", "groq", "groq"]


def test_all_failed_raises_with_attempts():
    db, user = make_user_with_keys([("gemini", "a-key-xxxxxx", 1)])

    def task(provider, key):
        raise ProviderError("temporary", "503")

    with pytest.raises(AllProvidersFailed) as exc:
        run_with_fallback(db, user, "text", task)
    assert len(exc.value.attempts) == 1


def test_no_keys_message():
    db, user = make_user_with_keys([])
    with pytest.raises(AllProvidersFailed, match="Add one"):
        run_with_fallback(db, user, "youtube", lambda p, k: None)
