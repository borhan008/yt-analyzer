"""App settings, read from environment variables."""
import os
import warnings

ENV = os.getenv("APP_ENV", "development")
ON_VERCEL = bool(os.getenv("VERCEL"))  # set automatically by Vercel
IS_PROD = ENV == "production" or ON_VERCEL

# Problems that stop the API from working. We don't crash on import (Vercel would only show
# a blank 500 page); instead every /api call answers with a JSON error naming what's missing.
CONFIG_ERRORS: list[str] = []

# --- Database -------------------------------------------------------------
_db_url = os.getenv("DATABASE_URL", "").strip()
if not _db_url:
    if ON_VERCEL:
        CONFIG_ERRORS.append("DATABASE_URL is not set. Add your Neon Postgres connection string in Vercel → "
                             "Settings → Environment Variables, then redeploy.")
        _db_url = "sqlite:////tmp/yt-analyzer.db"  # lets the app start so it can report the problem
    else:
        _db_url = "sqlite:///./local.db"
# Neon / Vercel Postgres give "postgres://" or "postgresql://" URLs;
# SQLAlchemy needs the psycopg (v3) driver name.
if _db_url.startswith("postgres://"):
    _db_url = "postgresql://" + _db_url[len("postgres://"):]
if _db_url.startswith("postgresql://"):
    _db_url = "postgresql+psycopg://" + _db_url[len("postgresql://"):]
DATABASE_URL = _db_url

# --- Secrets --------------------------------------------------------------
_DEV_JWT = "dev-only-jwt-secret-change-me"
_DEV_ENC = "ZGV2LW9ubHktZW5jcnlwdGlvbi1rZXktY2hhbmdlLW1lIQ="  # dev only

JWT_SECRET = os.getenv("JWT_SECRET", "")
ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY", "")

if not JWT_SECRET or not ENCRYPTION_KEY:
    if IS_PROD:
        missing = [n for n, v in (("JWT_SECRET", JWT_SECRET), ("ENCRYPTION_KEY", ENCRYPTION_KEY)) if not v]
        CONFIG_ERRORS.append(f"{' and '.join(missing)} not set. Add {'them' if len(missing) > 1 else 'it'} in Vercel → "
                             "Settings → Environment Variables (see the README), then redeploy.")
    else:
        warnings.warn("Using development secrets. Set JWT_SECRET and ENCRYPTION_KEY.")
    JWT_SECRET = JWT_SECRET or _DEV_JWT
    ENCRYPTION_KEY = ENCRYPTION_KEY or _DEV_ENC

JWT_EXPIRE_DAYS = int(os.getenv("JWT_EXPIRE_DAYS", "7"))
COOKIE_NAME = "yta_session"

# Shared secret Vercel Cron sends as "Authorization: Bearer <CRON_SECRET>" (Day 2).
CRON_SECRET = os.getenv("CRON_SECRET", "")

# --- Default AI models (can be overridden per deployment) -----------------
MODELS = {
    "gemini": os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
    "groq": os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
    "openrouter": os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct:free"),
    "openai": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
    "cloudflare_ai": os.getenv("CLOUDFLARE_TEXT_MODEL", "@cf/meta/llama-3.3-70b-instruct-fp8-fast"),
}

HTTP_TIMEOUT = float(os.getenv("HTTP_TIMEOUT", "45"))
