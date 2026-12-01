"""Auto-fallback router.

Runs a task with the user's keys for a category (e.g. "text"), in priority
order. If a key is rate-limited, out of quota, invalid or the provider is down,
the key is marked accordingly and the next key is tried automatically.
"""
from datetime import datetime, timedelta, timezone
from typing import Callable, TypeVar

from sqlalchemy.orm import Session

from ..models import ApiKey, User
from ..security import decrypt_secret
from .errors import AllProvidersFailed, ProviderError
from .providers import CATEGORIES

T = TypeVar("T")

COOLDOWNS = {
    "rate_limit": timedelta(minutes=2),
    "temporary": timedelta(seconds=30),
}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _next_utc_midnight() -> datetime:
    now = _now()
    return (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)


def _reset_daily(key: ApiKey) -> None:
    today = _now().date()
    if key.usage_date != today:
        key.usage_date = today
        key.usage_today = 0


def is_available(key: ApiKey) -> tuple[bool, str]:
    """Can the router use this key right now? Returns (ok, reason)."""
    if not key.enabled:
        return False, "disabled"
    if key.status == "invalid":
        return False, "invalid key"
    cooldown = _as_utc(key.cooldown_until)
    if cooldown and cooldown > _now():
        return False, f"cooling down until {cooldown:%H:%M} UTC"
    _reset_daily(key)
    if key.daily_limit is not None and key.usage_today >= key.daily_limit:
        return False, "daily limit reached"
    return True, ""


def record_success(key: ApiKey) -> None:
    _reset_daily(key)
    key.usage_today += 1
    key.total_usage += 1
    key.last_used_at = _now()
    key.status = "active"
    key.last_error = None
    key.cooldown_until = None


def record_failure(key: ApiKey, err: ProviderError) -> None:
    key.last_error = f"{err.kind}: {err.message}"[:300]
    key.last_used_at = _now()
    if err.kind == "invalid":
        key.status = "invalid"
    elif err.kind == "quota":
        key.status = "rate_limited"
        key.cooldown_until = _next_utc_midnight()
    elif err.kind in COOLDOWNS:
        key.status = "rate_limited" if err.kind == "rate_limit" else "error"
        key.cooldown_until = _now() + COOLDOWNS[err.kind]
    # bad_request: not the key's fault, leave status alone


def ordered_keys(db: Session, user: User, category: str) -> list[ApiKey]:
    providers = CATEGORIES[category]
    return (
        db.query(ApiKey)
        .filter(ApiKey.user_id == user.id, ApiKey.provider.in_(providers))
        .order_by(ApiKey.priority.asc(), ApiKey.id.asc())
        .all()
    )


def run_with_fallback(db: Session, user: User, category: str, task: Callable[..., T],
                      per_model: bool = False) -> tuple[T, ApiKey]:
    """Run `task` with the user's keys for `category`, falling back on failure.

    per_model=False: task(provider, plain_key)
    per_model=True:  task(provider, plain_key, model) - each of the key's models is tried in
                     order before moving on to the next key (free tiers limit each model separately).
    Returns (result, key_used); key_used.last_model holds the model that worked.
    """
    attempts: list[dict] = []
    for key in ordered_keys(db, user, category):
        ok, _reason = is_available(key)
        if not ok:
            continue
        try:
            plain = decrypt_secret(user.id, key.encrypted_key)
        except ValueError as exc:
            attempts.append({"provider": key.provider, "key_id": key.id, "error": str(exc)})
            continue
        models: list[str | None] = [m for m in (key.models or []) if m] or [None] if per_model else [None]
        last_err: ProviderError | None = None
        for model in models:
            try:
                result = task(key.provider, plain, model) if per_model else task(key.provider, plain)
            except ProviderError as err:
                last_err = err
                attempts.append({"provider": key.provider, "key_id": key.id, "model": model,
                                 "error": f"{err.kind}: {err.message}"})
                if err.kind == "invalid":  # the key itself is bad - other models won't help
                    break
                continue
            record_success(key)
            key.last_model = model
            db.commit()
            return result, key
        if last_err:
            record_failure(key, last_err)
            db.commit()
    db.commit()
    raise AllProvidersFailed(category, attempts)
