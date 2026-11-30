"""Passwords, sessions (JWT) and API-key encryption.

API keys are encrypted with Fernet (AES-128-CBC + HMAC-SHA256). Each user gets
their own encryption key, derived from the server master key (ENCRYPTION_KEY)
with HKDF. So:
  * the database only holds ciphertext - a DB leak doesn't reveal keys;
  * one user's ciphertext can't be decrypted with another user's derived key;
  * plain keys are never sent back to the browser, only a masked hint.
"""
import base64
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from .config import ENCRYPTION_KEY, JWT_EXPIRE_DAYS, JWT_SECRET

# --- Passwords ------------------------------------------------------------

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode()[:72], bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode()[:72], hashed.encode())
    except ValueError:
        return False


# --- Sessions -------------------------------------------------------------

def create_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {"sub": str(user_id), "iat": now, "exp": now + timedelta(days=JWT_EXPIRE_DAYS)}
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def decode_token(token: str) -> int | None:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        return int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        return None


# --- API-key encryption ---------------------------------------------------

def _master_bytes() -> bytes:
    raw = ENCRYPTION_KEY.encode()
    try:
        decoded = base64.urlsafe_b64decode(raw)
        if len(decoded) >= 32:
            return decoded
    except Exception:
        pass
    return raw


def _user_fernet(user_id: int) -> Fernet:
    hkdf = HKDF(algorithm=hashes.SHA256(), length=32, salt=b"yt-analyzer/v1", info=f"user:{user_id}".encode())
    return Fernet(base64.urlsafe_b64encode(hkdf.derive(_master_bytes())))


def encrypt_secret(user_id: int, plain: str) -> str:
    return _user_fernet(user_id).encrypt(plain.encode()).decode()


def decrypt_secret(user_id: int, token: str) -> str:
    try:
        return _user_fernet(user_id).decrypt(token.encode()).decode()
    except InvalidToken as exc:
        raise ValueError("Could not decrypt key (wrong ENCRYPTION_KEY?)") from exc


def mask_secret(plain: str) -> str:
    plain = plain.strip()
    if len(plain) <= 8:
        return "••••" + plain[-2:]
    return f"{plain[:4]}••••{plain[-4:]}"
