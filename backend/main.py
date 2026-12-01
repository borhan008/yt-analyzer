"""FastAPI application. Locally: `uvicorn backend.main:app --reload --port 8000`."""
import re

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .config import CONFIG_ERRORS
from .db import init_db
from .routers import ai, auth, channels, content, dashboard, keys, weekly
from .services.errors import AllProvidersFailed

# Problems found at startup. The app still starts, so it can explain them in JSON
# instead of crashing (a crashed Vercel function only shows a blank HTML 500 page).
STARTUP_ERRORS: list[str] = list(CONFIG_ERRORS)


def _redact(text: str) -> str:
    """Never echo credentials from a connection string back to the browser."""
    return re.sub(r"://[^@\s/]+@", "://***@", text)


if not CONFIG_ERRORS:
    # Simple schema management for a course project: create missing tables/columns on startup.
    try:
        init_db()
    except Exception as exc:  # noqa: BLE001 - report any DB problem to the user
        first_line = str(exc).strip().splitlines()[0] if str(exc).strip() else type(exc).__name__
        STARTUP_ERRORS.append(
            f"Can't connect to the database ({type(exc).__name__}: {_redact(first_line)[:200]}). "
            "Check DATABASE_URL (use Neon's pooled connection string), then redeploy."
        )

app = FastAPI(title="yt-analyzer API", version="0.1.0", docs_url="/api/docs", openapi_url="/api/openapi.json")


@app.middleware("http")
async def misconfigured_guard(request: Request, call_next):
    if STARTUP_ERRORS and request.url.path.startswith("/api") and request.url.path != "/api/health":
        return JSONResponse(status_code=503, content={"detail": "Server setup problem: " + " ".join(STARTUP_ERRORS)})
    return await call_next(request)


@app.exception_handler(AllProvidersFailed)
def all_failed_handler(_req: Request, exc: AllProvidersFailed):
    return JSONResponse(status_code=503, content={"detail": str(exc), "attempts": exc.attempts})


@app.get("/api/health")
def health():
    if STARTUP_ERRORS:
        return JSONResponse(status_code=503, content={"ok": False, "problems": STARTUP_ERRORS})
    return {"ok": True}


app.include_router(auth.router)
app.include_router(keys.router)
app.include_router(channels.router)
app.include_router(dashboard.router)
app.include_router(ai.router)
app.include_router(weekly.router)
app.include_router(content.router)
