"""Keyless YouTube data: used when the user has no YouTube API key (or all keys fail).

Sources:
  * the channel page (https://www.youtube.com/@handle): channel ID (canonical link),
    title, avatar, description and the subscriber count text;
  * the public RSS feed (https://www.youtube.com/feeds/videos.xml?channel_id=...):
    the 15 most recent videos with views, likes (star-rating count) and a /shorts/ link for Shorts.

Limits compared with the official API: only 15 videos, no comment counts, no video duration
and no exact subscriber count. YouTube may also block requests from cloud servers.
"""
import html
import re
import xml.etree.ElementTree as ET
from datetime import datetime

import httpx

from ..config import HTTP_TIMEOUT

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/131.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}
COOKIES = {"SOCS": "CAI"}  # skip the EU cookie-consent interstitial
NS = {"atom": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015",
      "media": "http://search.yahoo.com/mrss/"}


class PublicFetchError(Exception):
    pass


def _get(url: str) -> httpx.Response:
    try:
        resp = httpx.get(url, headers=HEADERS, cookies=COOKIES, follow_redirects=True, timeout=HTTP_TIMEOUT)
    except httpx.HTTPError as exc:
        raise PublicFetchError(f"Could not reach YouTube ({exc.__class__.__name__})") from exc
    if resp.status_code == 404:
        raise PublicFetchError("Channel not found")
    if resp.status_code != 200:
        raise PublicFetchError(f"YouTube returned HTTP {resp.status_code}")
    return resp


def parse_count(text: str) -> int:
    """'21.5M' -> 21500000, '1,234' -> 1234, '980K' -> 980000."""
    text = text.strip().replace(",", "")
    m = re.fullmatch(r"([\d.]+)\s*([KMB]?)", text, re.IGNORECASE)
    if not m:
        return 0
    mult = {"": 1, "K": 1_000, "M": 1_000_000, "B": 1_000_000_000}[m.group(2).upper()]
    return int(float(m.group(1)) * mult)


def _meta(page: str, prop: str) -> str | None:
    m = re.search(rf'<meta (?:property|name)="{re.escape(prop)}" content="([^"]*)"', page)
    return html.unescape(m.group(1)) if m else None


def parse_channel_page(page: str) -> dict:
    m = re.search(r'<link rel="canonical" href="https://www\.youtube\.com/channel/(UC[\w-]{22})"', page)
    if not m:
        raise PublicFetchError("Couldn't read this channel page (it may not exist)")
    handle = re.search(r'"canonicalBaseUrl":"/(@[^"]+)"', page)
    subs = re.search(r"([\d.,]+\s?[KMB]?) subscribers", page)
    return {
        "youtube_id": m.group(1),
        "title": _meta(page, "og:title") or "",
        "handle": handle.group(1) if handle else None,
        "description": _meta(page, "og:description") or "",
        "thumbnail_url": _meta(page, "og:image"),
        "subscribers": parse_count(subs.group(1)) if subs else 0,
    }


def parse_feed(xml_text: str) -> list[dict]:
    root = ET.fromstring(xml_text)
    videos = []
    for e in root.findall("atom:entry", NS):
        vid = e.findtext("yt:videoId", default="", namespaces=NS)
        link = e.find("atom:link", NS)
        href = link.get("href", "") if link is not None else ""
        group = e.find("media:group", NS)
        thumb = group.find("media:thumbnail", NS) if group is not None else None
        stats = group.find("media:community/media:statistics", NS) if group is not None else None
        rating = group.find("media:community/media:starRating", NS) if group is not None else None
        published = e.findtext("atom:published", default="", namespaces=NS)
        videos.append({
            "youtube_id": vid,
            "title": e.findtext("atom:title", default="", namespaces=NS),
            "description": ((group.findtext("media:description", default="", namespaces=NS)
                             if group is not None else "") or "")[:2000],
            "thumbnail_url": thumb.get("url") if thumb is not None else None,
            "tags": [],
            "published_at": datetime.fromisoformat(published) if published else None,
            "duration_seconds": 0,  # not available in the feed
            "is_short": "/shorts/" in href,
            "views": int(stats.get("views", 0)) if stats is not None else 0,
            "likes": int(rating.get("count", 0)) if rating is not None else 0,
            "comments": 0,
        })
    return videos


def channel_page_url(lookup_type: str, value: str) -> str:
    if lookup_type == "id":
        return f"https://www.youtube.com/channel/{value}"
    if lookup_type == "username":
        return f"https://www.youtube.com/user/{value}"
    return f"https://www.youtube.com/{value}"  # @handle


def get_channel(lookup_type: str, value: str) -> dict:
    info = parse_channel_page(_get(channel_page_url(lookup_type, value)).text)
    # Only return what we actually know, so a resync never overwrites better API data with blanks.
    return {k: v for k, v in info.items() if v or k in ("youtube_id", "title")}


def get_recent_videos(channel_id: str) -> list[dict]:
    resp = _get(f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}")
    try:
        return parse_feed(resp.text)
    except ET.ParseError as exc:
        raise PublicFetchError("YouTube feed was not valid XML") from exc
