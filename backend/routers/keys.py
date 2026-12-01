"""API key vault: add, list (masked), update, test, delete."""
from fastapi import APIRouter, Depends, HTTPException
import re

from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..models import ApiKey, User, iso
from ..security import decrypt_secret, encrypt_secret, mask_secret
from ..services import images, youtube
from ..services.errors import ProviderError
from ..services.providers import (
    CLOUDFLARE_PROVIDERS,
    PROVIDERS,
    cloudflare_token_works,
    default_model,
    diagnose_cloudflare,
    generate_text,
    list_models,
)
from ..services.router import is_available, record_failure, record_success

router = APIRouter(prefix="/api/keys", tags=["keys"])


MODEL_RE = re.compile(r"^[\w.\-:/@]{1,120}$")
MAX_MODELS = 10


def clean_models(v: list[str] | None) -> list[str] | None:
    if v is None:
        return None
    out: list[str] = []
    for m in v:
        m = m.strip()
        if not m:
            continue
        if not MODEL_RE.match(m):
            raise ValueError(f"Invalid model name: {m[:40]}")
        if m not in out:
            out.append(m)
    if len(out) > MAX_MODELS:
        raise ValueError(f"Up to {MAX_MODELS} models per key")
    return out


class KeyIn(BaseModel):
    provider: str
    key: str = Field(min_length=8, max_length=500)
    label: str = Field(default="", max_length=80)
    priority: int = Field(default=100, ge=0, le=10000)
    daily_limit: int | None = Field(default=None, ge=1)
    models: list[str] | None = None

    _models = field_validator("models")(classmethod(lambda cls, v: clean_models(v)))


class KeyPatch(BaseModel):
    label: str | None = Field(default=None, max_length=80)
    priority: int | None = Field(default=None, ge=0, le=10000)
    daily_limit: int | None = Field(default=None, ge=1)
    clear_daily_limit: bool = False
    enabled: bool | None = None
    models: list[str] | None = None
    # Replace the secret. Blank / missing = keep the current one.
    key: str | None = Field(default=None, max_length=500)
    # Cloudflare keys are "ACCOUNT_ID:API_TOKEN": either part can be changed on its own.
    account_id: str | None = Field(default=None, max_length=64)
    token: str | None = Field(default=None, max_length=500)

    _models = field_validator("models")(classmethod(lambda cls, v: clean_models(v)))


def cloudflare_account(k: ApiKey) -> str | None:
    """The Account ID part of a Cloudflare key. It identifies the account but isn't a secret, so we show it
    to help users fix a wrong ID. The token part is never returned."""
    if k.provider not in CLOUDFLARE_PROVIDERS:
        return None
    try:
        return decrypt_secret(k.user_id, k.encrypted_key).partition(":")[0] or None
    except Exception:  # noqa: BLE001 - a key we can't read just shows no account id
        return None


def set_secret(k: ApiKey, plain: str) -> None:
    """Store a new secret and reset the health info that belonged to the old one."""
    k.encrypted_key = encrypt_secret(k.user_id, plain)
    k.key_hint = mask_secret(plain)
    k.status, k.last_error, k.cooldown_until = "untested", None, None


def key_out(k: ApiKey) -> dict:
    """Never includes the plain key or the ciphertext."""
    ok, reason = is_available(k)
    return {
        "id": k.id,
        "provider": k.provider,
        "provider_label": PROVIDERS.get(k.provider, {}).get("label", k.provider),
        "category": PROVIDERS.get(k.provider, {}).get("category"),
        "label": k.label,
        "hint": k.key_hint,
        "priority": k.priority,
        "enabled": k.enabled,
        "status": k.status,
        "available": ok,
        "unavailable_reason": reason or None,
        "daily_limit": k.daily_limit,
        "usage_today": k.usage_today,
        "total_usage": k.total_usage,
        "last_error": k.last_error,
        "last_used_at": iso(k.last_used_at),
        "created_at": iso(k.created_at),
        "models": k.models or [],
        "default_model": default_model(k.provider),
        "last_model": k.last_model,
        "account_id": cloudflare_account(k),
    }


def _own_key(db: Session, user: User, key_id: int) -> ApiKey:
    k = db.get(ApiKey, key_id)
    if not k or k.user_id != user.id:
        raise HTTPException(404, "Key not found")
    return k


@router.get("/providers")
def providers():
    return [{"id": pid, **meta} for pid, meta in PROVIDERS.items()]


@router.get("")
def list_keys(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    keys = db.query(ApiKey).filter(ApiKey.user_id == user.id).order_by(ApiKey.priority, ApiKey.id).all()
    out = [key_out(k) for k in keys]
    db.commit()  # persist daily-usage resets done by is_available
    return out


@router.post("", status_code=201)
def add_key(body: KeyIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if body.provider not in PROVIDERS:
        raise HTTPException(400, f"Unknown provider. Use one of: {', '.join(PROVIDERS)}")
    plain = body.key.strip()
    if body.provider in CLOUDFLARE_PROVIDERS and ":" not in plain:
        raise HTTPException(400, "For Cloudflare, paste ACCOUNT_ID:API_TOKEN (your account ID, a colon, then the token)")
    k = ApiKey(
        user_id=user.id, provider=body.provider, label=body.label.strip(),
        encrypted_key=encrypt_secret(user.id, plain), key_hint=mask_secret(plain),
        priority=body.priority, daily_limit=body.daily_limit,
        models=(body.models or None) if PROVIDERS[body.provider]["category"] == "text" else None,
    )
    db.add(k)
    db.commit()
    return key_out(k)


@router.patch("/{key_id}")
def update_key(key_id: int, body: KeyPatch, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    k = _own_key(db, user, key_id)
    if body.label is not None:
        k.label = body.label.strip()
    if body.priority is not None:
        k.priority = body.priority
    if body.clear_daily_limit:
        k.daily_limit = None
    elif body.daily_limit is not None:
        k.daily_limit = body.daily_limit
    if body.enabled is not None:
        k.enabled = body.enabled
    if body.models is not None:
        if PROVIDERS.get(k.provider, {}).get("category") != "text":
            raise HTTPException(400, "Models can only be set for AI text keys")
        new_models = body.models or None
        if new_models != k.models and k.status == "rate_limited":
            # The cooldown was earned by the old model list; give the new models a chance right away.
            k.cooldown_until = None
            k.status = "untested"
        k.models = new_models
    if k.provider in CLOUDFLARE_PROVIDERS and (body.account_id or body.token):
        old_account, _, old_token = decrypt_secret(user.id, k.encrypted_key).partition(":")
        account = (body.account_id or old_account).strip()
        token = (body.token or "").strip() or old_token
        if not account or not token:
            raise HTTPException(400, "Enter both the Account ID and the API token")
        set_secret(k, f"{account}:{token}")
    elif body.key and body.key.strip():
        plain = body.key.strip()
        if len(plain) < 8:
            raise HTTPException(400, "That key looks too short")
        if k.provider in CLOUDFLARE_PROVIDERS and ":" not in plain:
            raise HTTPException(400, "For Cloudflare, enter the Account ID and the API token")
        set_secret(k, plain)
    db.commit()
    return key_out(k)


@router.get("/{key_id}/models")
def available_models(key_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Ask the provider which models this key can use."""
    k = _own_key(db, user, key_id)
    if PROVIDERS.get(k.provider, {}).get("category") != "text":
        raise HTTPException(400, "Model lists are only available for AI text keys")
    try:
        return {"models": list_models(k.provider, decrypt_secret(user.id, k.encrypted_key))}
    except ProviderError as err:
        raise HTTPException(400, f"Couldn't load models: {err.message}") from err


@router.delete("/{key_id}")
def delete_key(key_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(_own_key(db, user, key_id))
    db.commit()
    return {"ok": True}


@router.post("/{key_id}/test")
def test_key(key_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Make one tiny real call with this key (and each of its models) and update its status."""
    k = _own_key(db, user, key_id)
    plain = decrypt_secret(user.id, k.encrypted_key)
    if PROVIDERS[k.provider]["category"] == "text":
        results = []
        for model in (k.models or [default_model(k.provider)]):
            try:
                generate_text(k.provider, plain, "Reply with the single word: ok", model=model)
                results.append({"model": model, "ok": True})
            except ProviderError as err:
                if err.kind == "invalid" and k.provider in CLOUDFLARE_PROVIDERS:
                    # Keep Cloudflare's real answer and add an explanation. If the key works on a tiny call,
                    # it's this model that fails, so don't mark the whole key invalid.
                    kind = "bad_request" if cloudflare_token_works(plain) else "invalid"
                    err = ProviderError(kind, f"{err.message}. {diagnose_cloudflare(plain)}")
                results.append({"model": model, "ok": False, "error": f"{err.kind}: {err.message}"})
                if err.kind == "invalid":
                    record_failure(k, err)
                    db.commit()
                    return {"ok": False, "error": f"{err.kind}: {err.message}", "models": results, "key": key_out(k)}
        working = [r for r in results if r["ok"]]
        if working:
            record_success(k)
            k.cooldown_until = None
        else:
            k.status = "error"
            k.last_error = results[-1]["error"][:300]
        db.commit()
        return {"ok": bool(working), "error": None if working else "No model on this key worked",
                "models": results, "key": key_out(k)}
    try:
        if k.provider == "youtube":
            youtube.test_key(plain)
        else:
            images.test_key(k.provider, plain)
    except ProviderError as err:
        if err.kind == "invalid" and k.provider in CLOUDFLARE_PROVIDERS:
            err = ProviderError("invalid", f"{err.message}. {diagnose_cloudflare(plain)}")
        record_failure(k, err)
        db.commit()
        return {"ok": False, "error": f"{err.kind}: {err.message}", "key": key_out(k)}
    record_success(k)
    k.cooldown_until = None
    db.commit()
    return {"ok": True, "key": key_out(k)}
