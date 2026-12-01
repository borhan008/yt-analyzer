"""AI layer: grounded prompts + reliable JSON output, on top of the auto-fallback router.

Design:
  * Numbers are computed in Python (analytics.py); the LLM only gets a compact, factual
    summary of the user's channels. That keeps prompts small and answers grounded.
  * Every call asks for JSON. If a provider returns something that isn't valid JSON,
    we treat it like a failed call and the router moves on to the next key/provider.
"""
import json
import re

from sqlalchemy.orm import Session

from ..models import Channel, User
from .analytics import analyze_channel
from .errors import ProviderError
from .providers import default_model, generate_text
from .router import run_with_fallback

SYSTEM = (
    "You are a sharp, practical YouTube growth strategist. You base every suggestion on the data you are given, "
    "you are specific (real titles, real angles), and you never invent statistics. "
    "Always answer with a single valid JSON object and nothing else."
)


# ---------------------------------------------------------------------------
# JSON handling
# ---------------------------------------------------------------------------

def extract_json(text: str) -> dict:
    """Parse the first JSON object in an LLM reply (handles ```json fences and chatter around it)."""
    if not text or not text.strip():
        raise ValueError("empty reply")
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.IGNORECASE)
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start == -1 or end <= start:
            raise ValueError("no JSON object in reply") from None
        snippet = cleaned[start:end + 1]
        snippet = re.sub(r",\s*([}\]])", r"\1", snippet)  # trailing commas
        data = json.loads(snippet)
    if not isinstance(data, dict):
        raise ValueError("reply is not a JSON object")
    return data


def ask_json(db: Session, user: User, prompt: str, system: str = SYSTEM) -> tuple[dict, str]:
    """Run a prompt through the user's text keys (with fallback). Returns (data, provider_used)."""
    def task(provider: str, key: str, model: str | None) -> dict:
        reply = generate_text(provider, key, prompt, system=system, json_mode=True, model=model)
        try:
            return extract_json(reply)
        except (ValueError, json.JSONDecodeError) as exc:
            # Not the key's fault - "bad_request" doesn't cool the key down, but we still try the next one.
            raise ProviderError("bad_request", f"invalid JSON from model: {exc}") from exc

    data, key = run_with_fallback(db, user, "text", task, per_model=True)
    return data, f"{key.provider} · {key.last_model or default_model(key.provider)}"


# ---------------------------------------------------------------------------
# Grounding: compact facts about the user's channels
# ---------------------------------------------------------------------------

def channel_facts(c: Channel, outliers: int = 8, recent: int = 10) -> dict:
    a = analyze_channel(c)
    facts = {
        "name": c.title,
        "subscribers": c.subscribers,
        "description": (c.description or "")[:300],
    }
    if not a.get("has_data"):
        return {**facts, "videos": "no data yet"}
    vids_by_date = sorted(c.videos, key=lambda v: v.published_at or c.created_at, reverse=True)
    return {
        **facts,
        "videos_analyzed": a["video_count_analyzed"],
        "median_views": a["median_views"],
        "uploads_per_week": a["uploads_per_week"],
        "best_weekday": a["best_weekday"],
        "engagement_rate_pct": a["engagement_rate"],
        "shorts": a["shorts"],
        "long_form": a["long_form"],
        "outlier_videos": [
            {"title": o["title"], "views": o["views"], "boom_score": o["boom_score"], "is_short": o["is_short"]}
            for o in a["outliers"][:outliers]
        ],
        "recent_titles": [v.title for v in vids_by_date[:recent]],
    }


def niche_context(db: Session, user: User) -> dict:
    channels = db.query(Channel).filter(Channel.user_id == user.id).all()
    mine = next((c for c in channels if c.is_mine), None)
    return {
        "my_channel": channel_facts(mine) if mine else None,
        "competitors": [channel_facts(c, outliers=6, recent=6) for c in channels if not c.is_mine][:8],
    }


def has_channels(db: Session, user: User) -> bool:
    return db.query(Channel).filter(Channel.user_id == user.id).count() > 0


def dumps(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, default=str)


# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------

def channel_analysis_prompt(facts: dict) -> str:
    return f"""Analyze this YouTube channel using ONLY the data below.

DATA:
{dumps(facts)}

Return JSON:
{{
  "summary": "2-3 sentences: what the channel is about and how it performs",
  "content_pillars": ["3-5 recurring topics/series"],
  "title_patterns": ["3-5 patterns in titles that perform well, with an example each"],
  "what_works": ["3-5 concrete things driving the outlier videos"],
  "what_to_avoid": ["2-4 things that underperform"],
  "opportunities": ["3 specific next videos or experiments for this channel"]
}}"""


def compare_prompt(ctx: dict) -> str:
    return f"""Compare MY channel with my competitors using ONLY the data below.

DATA:
{dumps(ctx)}

Return JSON:
{{
  "summary": "2-3 sentences: where I stand vs the competitors",
  "topic_gaps": [{{"topic": "topic competitors win with that I haven't covered", "evidence": "competitor video title + views", "opportunity": "how I could do it my way"}}],
  "format_insights": ["shorts vs long-form, video length, series - what the data suggests for me"],
  "posting_insights": ["frequency / best day insights"],
  "strengths": ["what I already do better"],
  "quick_wins": ["3 things I can do this week"]
}}
Give 3-5 topic_gaps."""


KIND_TEXT = {
    "booming": "BOOMING: directly inspired by the outlier videos in the data (a new angle on a proven topic). "
               "Set source_video to the outlier title it builds on.",
    "new": "SOMETHING NEW: fresh topics or formats nobody in the data has covered yet, but that fit the niche.",
    "for_you": "FOR YOUR CHANNEL: fits my own channel's strengths and past hits.",
}


def ideas_prompt(ctx: dict, counts: dict[str, int], avoid_titles: list[str]) -> str:
    wanted = "\n".join(f"- {n} ideas of kind \"{k}\": {KIND_TEXT[k]}" for k, n in counts.items() if n > 0)
    avoid = "\n".join(f"- {t}" for t in avoid_titles[:40]) or "- (none)"
    return f"""Suggest YouTube video ideas for me, grounded in this data about my channel and my niche.

DATA:
{dumps(ctx)}

I WANT:
{wanted}

DON'T repeat these existing ideas/titles:
{avoid}

Return JSON:
{{
  "ideas": [
    {{
      "kind": "booming | new | for_you",
      "title": "a clickable title (max 70 chars)",
      "hook": "the first 1-2 sentences of the video",
      "reason": "why this could work, citing the data",
      "thumbnail_concept": "what the thumbnail shows + 2-4 words of text",
      "format": "long | short",
      "boom_score": 0-10 number, your honest estimate of breakout potential,
      "source_video": "outlier title it builds on, or null"
    }}
  ]
}}"""


LENGTHS = {
    "short": "a YouTube Short, 45-60 seconds (about 130-160 words)",
    "5": "about 5 minutes (about 700-800 words)",
    "10": "8-10 minutes (about 1300-1500 words)",
    "15": "15+ minutes (about 2200-2500 words; keep it tight)",
}


def script_prompt(item: dict, options: dict, channel_name: str | None) -> str:
    length = LENGTHS.get(str(options.get("length", "10")), LENGTHS["10"])
    extras = []
    if options.get("broll", True):
        extras.append("Add B-roll / visual notes in square brackets like [B-ROLL: ...] between lines.")
    if options.get("cta", True):
        extras.append("End with a natural call to action (subscribe / comment question).")
    if options.get("hook", True):
        extras.append("Open with a strong hook in the first 5 seconds; no 'hey guys welcome back'.")
    return f"""Write a complete, ready-to-record YouTube script.

VIDEO:
{dumps(item)}

SETTINGS:
- Channel: {channel_name or "my channel"}
- Length: {length}
- Tone: {options.get("tone", "engaging and clear")}
- Language: {options.get("language", "English")} (write the script, titles and description in this language)
- Audience: {options.get("audience") or "the channel's usual viewers"}
- {" ".join(extras)}
- Notes from me: {options.get("notes") or "none"}

Return JSON:
{{
  "title_options": ["3 title options"],
  "script": "the full script in Markdown: '## ' section headings (Hook, Intro, sections..., Outro), short spoken lines",
  "thumbnail_concept": "thumbnail idea + text",
  "description": "YouTube description, 2 short paragraphs + 3 hashtags",
  "tags": ["8-12 tags"]
}}"""


def post_prompt(ctx: dict, recent_posts: list[str], today: str) -> str:
    recent = "\n".join(f"- {p[:120]}" for p in recent_posts[:7]) or "- (none)"
    return f"""Write today's ({today}) YouTube community post for my channel.

DATA:
{dumps(ctx)}

Recent posts (don't repeat them):
{recent}

Mix it up between: a poll-style question, a behind-the-scenes note, a teaser for a video idea, a useful tip from the niche.
Keep it under 80 words, friendly, 1-2 emojis max.

Return JSON:
{{
  "text": "the post",
  "hashtags": ["2-3 hashtags without #"],
  "image_prompt": "a vivid prompt for an illustration to go with the post (no text in the image, no real people's faces)"
}}"""
