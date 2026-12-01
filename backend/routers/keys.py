"""API key vault: add, list (masked), update, test, delete."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..models import ApiKey, User, iso
from ..security import decrypt_secret, encrypt_secret, mask_secret
from ..services import images, youtube
from ..services.errors import ProviderError
from ..services.providers import PROVIDERS, generate_text
from ..services.router import is_available, record_failure, record_success

router = APIRouter(prefix="/api/keys", tags=["keys"])


class KeyIn(BaseModel):
    provider: str
    key: str = Field(min_length=8, max_length=500)
    label: str = Field(default="", max_length=80)
    priority: int = Field(default=100, ge=0, le=10000)
    daily_limit: int | None = Field(default=None, ge=1)


class KeyPatch(BaseModel):
    label: str | None = Field(default=None, max_length=80)
    priority: int | None = Field(default=None, ge=0, le=10000)
    daily_limit: int | None = Field(default=None, ge=1)
    clear_daily_limit: bool = False
    enabled: bool | None = None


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
    if body.provider == "cloudflare" and ":" not in plain:
        raise HTTPException(400, "For Cloudflare, paste ACCOUNT_ID:API_TOKEN (your account ID, a colon, then the token)")
    k = ApiKey(
        user_id=user.id, provider=body.provider, label=body.label.strip(),
        encrypted_key=encrypt_secret(user.id, plain), key_hint=mask_secret(plain),
        priority=body.priority, daily_limit=body.daily_limit,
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
    db.commit()
    return key_out(k)


@router.delete("/{key_id}")
def delete_key(key_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(_own_key(db, user, key_id))
    db.commit()
    return {"ok": True}


@router.post("/{key_id}/test")
def test_key(key_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Make one tiny real call with this key and update its status."""
    k = _own_key(db, user, key_id)
    plain = decrypt_secret(user.id, k.encrypted_key)
    try:
        if k.provider == "youtube":
            youtube.test_key(plain)
        elif PROVIDERS[k.provider]["category"] == "image":
            images.test_key(k.provider, plain)
        else:
            generate_text(k.provider, plain, "Reply with the single word: ok")
    except ProviderError as err:
        record_failure(k, err)
        db.commit()
        return {"ok": False, "error": f"{err.kind}: {err.message}", "key": key_out(k)}
    record_success(k)
    k.cooldown_until = None
    db.commit()
    return {"ok": True, "key": key_out(k)}
