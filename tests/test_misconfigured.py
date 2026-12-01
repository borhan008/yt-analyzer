"""On Vercel with missing env vars, the API must explain the problem in JSON instead of crashing."""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SCRIPT = """
import json
from fastapi.testclient import TestClient
from backend.main import app
c = TestClient(app)
h = c.get("/api/health")
r = c.post("/api/auth/register", json={"name": "a", "email": "a@b.co", "password": "password1"})
print(json.dumps({"health": [h.status_code, h.json()], "register": [r.status_code, r.json()]}))
"""


def run_app(env_overrides: dict) -> dict:
    env = {k: v for k, v in os.environ.items() if k not in ("DATABASE_URL", "JWT_SECRET", "ENCRYPTION_KEY", "APP_ENV")}
    env.update(env_overrides)
    out = subprocess.run([sys.executable, "-c", SCRIPT], cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_vercel_without_env_vars_reports_json_errors():
    res = run_app({"VERCEL": "1"})
    status, body = res["health"]
    assert status == 503 and body["ok"] is False
    problems = " ".join(body["problems"])
    assert "DATABASE_URL" in problems and "JWT_SECRET" in problems and "ENCRYPTION_KEY" in problems
    status, body = res["register"]
    assert status == 503 and "DATABASE_URL" in body["detail"]  # JSON, not an HTML 500 page


def test_bad_database_url_is_reported_without_password():
    res = run_app({"VERCEL": "1", "JWT_SECRET": "x" * 40, "ENCRYPTION_KEY": "y" * 44,
                   "DATABASE_URL": "postgresql://user:hunter2@127.0.0.1:1/db?connect_timeout=2"})
    status, body = res["health"]
    assert status == 503
    text = json.dumps(body)
    assert "database" in text.lower() and "hunter2" not in text
