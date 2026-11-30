"""YouTube Data API v3 client (plain HTTP, one key per call)."""
import re
from datetime import datetime
from urllib.parse import urlparse

import httpx

from ..config import HTTP_TIMEOUT
from .errors import ProviderError, error_from_response

API = "https://www.googleapis.com/youtube/v3"


def _get(path: str, key: str, params: dict) -> dict:
    try:
        resp = httpx.get(f"{API}/{path}", params={**params, "key": key}, timeout=HTTP_TIMEOUT)
    except httpx.HTTPError as exc:
        raise ProviderError("temporary", f"network: {exc.__class__.__name__}") from exc
    if resp.status_code != 200:
        raise error_from_response(resp)
    return resp.json()


def parse_channel_input(text: str) -> tuple[str, str]:
    """Turn what the user typed into (lookup_type, value).

    Accepts: https://youtube.com/@handle, /channel/UC..., /user/name, /c/name,
    @handle, a raw UC... id, or a plain name (treated as a handle).
    """
    text = text.strip()
    if not text:
        raise ValueError("Enter a channel URL, @handle or channel ID")
    if "youtube.com" in text or "youtu.be" in text:
        if not text.startswith("http"):
            text = "https://" + text
        parts = [p for p in urlparse(text).path.split("/") if p]
        if not parts:
            raise ValueError("That URL doesn't point to a channel")
        if parts[0].startswith("@"):
            return "handle", parts[0]
        if parts[0] == "channel" and len(parts) > 1:
            return "id", parts[1]
        if parts[0] == "user" and len(parts) > 1:
            return "username", parts[1]
        if parts[0] == "c" and len(parts) > 1:
            return "handle", "@" + parts[1]
        raise ValueError("Use a channel URL (with @handle or /channel/), not a video URL")
    if re.fullmatch(r"UC[\w-]{22}", text):
        return "id", text
    return "handle", text if text.startswith("@") else "@" + text.replace(" ", "")


def _int(d: dict, k: str) -> int:
    try:
        return int(d.get(k, 0))
    except (TypeError, ValueError):
        return 0


def _dt(s: str | None) -> datetime | None:
    if not s:
        return None
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _best_thumb(thumbs: dict) -> str | None:
    for size in ("maxres", "standard", "high", "medium", "default"):
        if size in thumbs:
            return thumbs[size]["url"]
    return None


def parse_duration(iso: str) -> int:
    """ISO 8601 duration (PT1H2M3S) -> seconds."""
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x) if x else 0 for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def get_channel(key: str, lookup_type: str, value: str) -> dict:
    params = {"part": "snippet,statistics,contentDetails"}
    if lookup_type == "id":
        params["id"] = value
    elif lookup_type == "username":
        params["forUsername"] = value
    else:
        params["forHandle"] = value
    data = _get("channels", key, params)
    items = data.get("items") or []
    if not items:
        raise ProviderError("bad_request", f"Channel not found: {value}")
    it = items[0]
    sn, st = it["snippet"], it.get("statistics", {})
    return {
        "youtube_id": it["id"],
        "title": sn.get("title", ""),
        "handle": sn.get("customUrl"),
        "description": sn.get("description", ""),
        "thumbnail_url": _best_thumb(sn.get("thumbnails", {})),
        "country": sn.get("country"),
        "published_at": _dt(sn.get("publishedAt")),
        "subscribers": _int(st, "subscriberCount"),
        "total_views": _int(st, "viewCount"),
        "video_count": _int(st, "videoCount"),
        "uploads_playlist": it.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads"),
    }


def get_recent_videos(key: str, uploads_playlist: str, limit: int = 50) -> list[dict]:
    """Latest videos from the channel's uploads playlist, with stats (costs ~2 quota units)."""
    pl = _get("playlistItems", key, {"part": "contentDetails", "playlistId": uploads_playlist,
                                     "maxResults": min(limit, 50)})
    ids = [i["contentDetails"]["videoId"] for i in pl.get("items", [])]
    if not ids:
        return []
    data = _get("videos", key, {"part": "snippet,statistics,contentDetails", "id": ",".join(ids)})
    videos = []
    for it in data.get("items", []):
        sn, st = it["snippet"], it.get("statistics", {})
        videos.append({
            "youtube_id": it["id"],
            "title": sn.get("title", ""),
            "description": (sn.get("description") or "")[:2000],
            "thumbnail_url": _best_thumb(sn.get("thumbnails", {})),
            "tags": (sn.get("tags") or [])[:30],
            "published_at": _dt(sn.get("publishedAt")),
            "duration_seconds": parse_duration(it.get("contentDetails", {}).get("duration", "")),
            "views": _int(st, "viewCount"),
            "likes": _int(st, "likeCount"),
            "comments": _int(st, "commentCount"),
        })
    return videos


def test_key(key: str) -> None:
    """Cheapest possible call (1 unit) to check a key works."""
    _get("i18nLanguages", key, {"part": "snippet", "hl": "en"})
