"""FastAPI application. Locally: `uvicorn backend.main:app --reload --port 8000`."""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .db import init_db
from .routers import ai, auth, channels, content, dashboard, keys, weekly
from .services.errors import AllProvidersFailed

# Simple schema management for a course project: create missing tables/columns on startup.
init_db()

app = FastAPI(title="yt-analyzer API", version="0.1.0", docs_url="/api/docs", openapi_url="/api/openapi.json")


@app.exception_handler(AllProvidersFailed)
def all_failed_handler(_req: Request, exc: AllProvidersFailed):
    return JSONResponse(status_code=503, content={"detail": str(exc), "attempts": exc.attempts})


@app.get("/api/health")
def health():
    return {"ok": True}


app.include_router(auth.router)
app.include_router(keys.router)
app.include_router(channels.router)
app.include_router(dashboard.router)
app.include_router(ai.router)
app.include_router(weekly.router)
app.include_router(content.router)
