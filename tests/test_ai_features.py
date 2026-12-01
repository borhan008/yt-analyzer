"""Day 2 AI features, with a fake LLM (no network)."""
import json
from datetime import datetime, timedelta, timezone

import pytest

from backend.db import SessionLocal
from backend.models import Channel, User, Video
from backend.services import ai, images
from backend.services.ai import extract_json
from backend.services.errors import ProviderError


# --- JSON parsing ------------------------------------------------------------

@pytest.mark.parametrize("reply", [
    '{"a": 1}',
    '```json\n{"a": 1}\n```',
    'Sure! Here you go:\n{"a": 1}\nHope that helps.',
    '{"a": 1,}',
])
def test_extract_json(reply):
    assert extract_json(reply) == {"a": 1}


@pytest.mark.parametrize("reply", ["", "no json here", "[1, 2]"])
def test_extract_json_rejects(reply):
    with pytest.raises(ValueError):
        extract_json(reply)


# --- Fake LLM ------------------------------------------------------------------

def fake_reply(prompt: str) -> str:
    if "Suggest YouTube video ideas" in prompt:
        return json.dumps({"ideas": [
            {"kind": k, "title": f"{k} idea {n}", "hook": "Hook", "reason": "Because data",
             "thumbnail_concept": "Big arrow", "format": "long", "boom_score": 7.5,
             "source_video": "Outlier video" if k == "booming" else None}
            for n, k in enumerate(["booming", "booming", "booming", "new", "new", "new", "for_you", "for_you", "for_you", "new"])
        ]})
    if "ready-to-record YouTube script" in prompt:
        return json.dumps({"title_options": ["T1", "T2", "T3"],
                           "script": "## Hook\n" + "This is a line of the script. " * 10,
                           "thumbnail_concept": "Face + arrow", "description": "Desc", "tags": ["a", "b"]})
    if "Compare MY channel" in prompt:
        return json.dumps({"summary": "You are behind", "topic_gaps": [], "quick_wins": ["Post more"]})
    if "Analyze this YouTube channel" in prompt:
        return json.dumps({"summary": "Good channel", "content_pillars": ["Science"]})
    if "community post" in prompt:
        return json.dumps({"text": "What should I make next? 🤔", "hashtags": ["#science"], "image_prompt": "a lab"})
    return "{}"


@pytest.fixture
def setup_user(auth_client, monkeypatch):
    """Logged-in user with a Groq key, my channel + a competitor, and a fake LLM."""
    calls = []

    def fake_generate(provider, key, prompt, system="", json_mode=False, model=None):
        calls.append(prompt)
        return fake_reply(prompt)

    monkeypatch.setattr(ai, "generate_text", fake_generate)
    auth_client.post("/api/keys", json={"provider": "groq", "key": "gsk_FAKEFAKEFAKE"})
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        user = db.query(User).one()
        for mine, name in ((True, "Mine"), (False, "Rival")):
            c = Channel(user_id=user.id, youtube_id=f"UC{name}", title=name, is_mine=mine, subscribers=1000)
            c.videos = [Video(youtube_id=f"{name}{i}", title=f"{name} video {i}", views=1000 * (5 if i == 0 else 1),
                              likes=10, comments=1, duration_seconds=600, published_at=now - timedelta(days=i * 4))
                        for i in range(6)]
            db.add(c)
        db.commit()
    return auth_client, calls


def test_ideas_generate_list_dismiss(setup_user):
    client, calls = setup_user
    r = client.post("/api/ideas/generate", json={"count": 9})
    assert r.status_code == 201, r.text
    ideas = r.json()
    assert {i["kind"] for i in ideas} == {"booming", "new", "for_you"}
    assert "Rival video 0" in calls[0]  # prompt is grounded in real outlier data
    client.patch(f"/api/ideas/{ideas[0]['id']}", json={"status": "dismissed"})
    assert len(client.get("/api/ideas").json()) == len(ideas) - 1


def test_ideas_need_channels(auth_client, monkeypatch):
    monkeypatch.setattr(ai, "generate_text", lambda *a, **k: "{}")
    auth_client.post("/api/keys", json={"provider": "groq", "key": "gsk_FAKEFAKEFAKE"})
    assert auth_client.post("/api/ideas/generate", json={"count": 3}).status_code == 400


def test_invalid_json_falls_back_to_next_provider(setup_user, monkeypatch):
    client, _ = setup_user
    client.post("/api/keys", json={"provider": "gemini", "key": "AIzaFAKEFAKE", "priority": 1})
    used = []

    def flaky(provider, key, prompt, system="", json_mode=False, model=None):
        used.append(provider)
        return "sorry, not json" if provider == "gemini" else fake_reply(prompt)

    monkeypatch.setattr(ai, "generate_text", flaky)
    assert client.post("/api/compare").status_code == 200
    assert used == ["gemini", "groq"]
    gemini = next(k for k in client.get("/api/keys").json() if k["provider"] == "gemini")
    assert gemini["status"] != "rate_limited"  # bad output doesn't cool the key down


def test_compare_and_channel_analysis_are_cached(setup_user):
    client, calls = setup_user
    assert client.get("/api/compare").json() is None
    assert client.post("/api/compare").json()["content"]["summary"] == "You are behind"
    assert client.get("/api/compare").json()["content"]["summary"] == "You are behind"
    cid = client.get("/api/channels").json()[0]["id"]
    assert client.post(f"/api/channels/{cid}/ai").json()["content"]["summary"] == "Good channel"
    n = len(calls)
    assert client.get(f"/api/channels/{cid}/ai").json()["content"]["content_pillars"] == ["Science"]
    assert len(calls) == n  # served from cache, no new AI call


def test_weekly_plan_full_flow(setup_user):
    client, _ = setup_user
    sugg = client.post("/api/weekly/suggestions", json={"count": 3}).json()
    assert len(sugg) >= 3
    pick = [s["id"] for s in sugg[:3]]

    # can't pick more than the chosen count
    assert client.post("/api/weekly", json={"count": 2, "idea_ids": pick}).status_code == 400

    plan = client.post("/api/weekly", json={"count": 3, "idea_ids": pick,
                                            "options": {"length": "short", "tone": "funny", "language": "Bangla"}}).json()
    assert plan["progress"] == {"done": 0, "scripted": 0, "total": 3, "percent": 0}
    item_id = plan["items"][0]["id"]

    item = client.post(f"/api/weekly/items/{item_id}/generate").json()
    assert item["status"] == "scripted" and item["script"].startswith("## Hook")
    assert item["title_options"] == ["T1", "T2", "T3"]
    assert client.get(f"/api/weekly/items/{item_id}").json()["script"] == item["script"]  # saved

    plan = client.patch(f"/api/weekly/items/{item_id}", json={"status": "done"}).json()
    assert plan["progress"]["done"] == 1 and plan["progress"]["percent"] == 33
    assert plan["is_current"] is True
    assert len(client.get("/api/weekly").json()) == 1


def test_script_prompt_uses_options():
    p = ai.script_prompt({"title": "X"}, {"length": "short", "language": "Bangla", "tone": "funny"}, "Mine")
    assert "YouTube Short" in p and "Bangla" in p and "funny" in p


def test_weekly_item_isolation(setup_user):
    client, _ = setup_user
    sugg = client.post("/api/weekly/suggestions", json={"count": 1}).json()
    plan = client.post("/api/weekly", json={"count": 1, "idea_ids": [sugg[0]["id"]]}).json()
    client.cookies.clear()
    client.post("/api/auth/register", json={"name": "B", "email": "b@x.co", "password": "password1"})
    assert client.get(f"/api/weekly/items/{plan['items'][0]['id']}").status_code == 404
    assert client.get(f"/api/weekly/{plan['id']}").status_code == 404


# --- Images & posts ------------------------------------------------------------

def test_image_falls_back_to_keyless_with_logo_flag(auth_client):
    r = auth_client.post("/api/images", json={"prompt": "a rocket over a city", "size": "16:9"})
    assert r.status_code == 201
    img = r.json()
    assert img["has_logo"] is True and img["src"].startswith("https://image.pollinations.ai/prompt/")
    assert "nologo" not in img["src"]


def test_image_uses_key_first(auth_client, monkeypatch):
    auth_client.post("/api/keys", json={"provider": "huggingface", "key": "hf_FAKEFAKEFAKE"})
    monkeypatch.setattr(images, "generate_with_key",
                        lambda p, k, prompt, w, h: {"src": "data:image/jpeg;base64,AAAA", "has_logo": False})
    img = auth_client.post("/api/images", json={"prompt": "a rocket"}).json()
    assert img["provider"] == "huggingface" and img["has_logo"] is False


def test_image_key_failure_then_keyless(auth_client, monkeypatch):
    auth_client.post("/api/keys", json={"provider": "huggingface", "key": "hf_FAKEFAKEFAKE"})

    def fail(*_a):
        raise ProviderError("quota", "out of credits")

    monkeypatch.setattr(images, "generate_with_key", fail)
    img = auth_client.post("/api/images", json={"prompt": "a rocket"}).json()
    assert img["has_logo"] is True


def test_cloudflare_key_format_checked(auth_client):
    r = auth_client.post("/api/keys", json={"provider": "cloudflare", "key": "justatokenwithoutaccount"})
    assert r.status_code == 400


def test_daily_post_once_per_day(setup_user):
    client, calls = setup_user
    p1 = client.post("/api/posts/today").json()
    assert p1["text"].startswith("What should I make next")
    assert p1["hashtags"] == ["science"] and p1["image"]["src"]
    n = len(calls)
    p2 = client.post("/api/posts/today").json()
    assert p2["id"] == p1["id"] and len(calls) == n  # same day -> same post, no new AI call
    p3 = client.post("/api/posts/today?replace=true").json()
    assert len(calls) == n + 1 and p3["image"]["id"] != p1["image"]["id"]  # regenerated
    assert len(client.get("/api/posts").json()) == 1


def test_cron_requires_secret(client, monkeypatch):
    from backend.routers import content
    monkeypatch.setattr(content, "CRON_SECRET", "s3cret")
    assert client.get("/api/cron/daily-post").status_code == 401
    assert client.get("/api/cron/daily-post", headers={"Authorization": "Bearer wrong"}).status_code == 401
    assert client.get("/api/cron/daily-post", headers={"Authorization": "Bearer s3cret"}).status_code == 200


def test_cron_creates_posts(setup_user, monkeypatch):
    client, _ = setup_user
    from backend.routers import content
    monkeypatch.setattr(content, "CRON_SECRET", "s3cret")
    r = client.get("/api/cron/daily-post", headers={"Authorization": "Bearer s3cret"}).json()
    assert r["created"] == 1
    r = client.get("/api/cron/daily-post", headers={"Authorization": "Bearer s3cret"}).json()
    assert r["created"] == 0  # already has today's post
