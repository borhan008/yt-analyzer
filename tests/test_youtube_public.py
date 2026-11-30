"""Keyless YouTube mode: parsers + fallback when there's no (working) YouTube key."""
from datetime import datetime, timezone

import pytest

from backend.services import youtube, youtube_public
from backend.services.errors import ProviderError
from backend.services.youtube_public import PublicFetchError, parse_channel_page, parse_count, parse_feed

PAGE = """
<html><head>
<meta property="og:title" content="Test &amp; Learn">
<meta property="og:description" content="We test things.">
<meta property="og:image" content="https://yt3.googleusercontent.com/avatar.jpg">
<link rel="canonical" href="https://www.youtube.com/channel/UCaaaaaaaaaaaaaaaaaaaaaa">
</head><body>
<script>{"channelId":"UCdecoydecoydecoydecoyde","canonicalBaseUrl":"/@testlearn","text":"1.2M subscribers"}</script>
</body></html>
"""

FEED = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/"
      xmlns="http://www.w3.org/2005/Atom">
 <entry>
  <yt:videoId>short1</yt:videoId>
  <title>A short</title>
  <link rel="alternate" href="https://www.youtube.com/shorts/short1"/>
  <published>2026-11-24T14:00:06+00:00</published>
  <media:group>
   <media:thumbnail url="https://i3.ytimg.com/vi/short1/hqdefault.jpg"/>
   <media:description>desc</media:description>
   <media:community><media:starRating count="1998"/><media:statistics views="77321"/></media:community>
  </media:group>
 </entry>
 <entry>
  <yt:videoId>long1</yt:videoId>
  <title>A long video</title>
  <link rel="alternate" href="https://www.youtube.com/watch?v=long1"/>
  <published>2026-11-17T15:01:31+00:00</published>
  <media:group>
   <media:community><media:starRating count="10"/><media:statistics views="500"/></media:community>
  </media:group>
 </entry>
</feed>"""


@pytest.mark.parametrize("text,n", [("21.5M", 21_500_000), ("980K", 980_000), ("1,234", 1234), ("2B", 2_000_000_000), ("?", 0)])
def test_parse_count(text, n):
    assert parse_count(text) == n


def test_parse_channel_page_uses_canonical_id_not_first_channel_id():
    info = parse_channel_page(PAGE)
    assert info["youtube_id"] == "UCaaaaaaaaaaaaaaaaaaaaaa"
    assert info["title"] == "Test & Learn"
    assert info["handle"] == "@testlearn"
    assert info["subscribers"] == 1_200_000


def test_parse_channel_page_without_canonical_fails():
    with pytest.raises(PublicFetchError):
        parse_channel_page("<html>nothing</html>")


def test_parse_feed():
    vids = parse_feed(FEED)
    assert [v["youtube_id"] for v in vids] == ["short1", "long1"]
    assert vids[0]["is_short"] is True and vids[1]["is_short"] is False
    assert vids[0]["views"] == 77321 and vids[0]["likes"] == 1998
    assert vids[0]["published_at"] == datetime(2026, 11, 24, 14, 0, 6, tzinfo=timezone.utc)


@pytest.fixture
def fake_public(monkeypatch):
    calls = []

    def get_channel(lookup_type, value):
        calls.append((lookup_type, value))
        return {"youtube_id": "UCaaaaaaaaaaaaaaaaaaaaaa", "title": "Test & Learn", "subscribers": 1200}

    monkeypatch.setattr(youtube_public, "get_channel", get_channel)
    monkeypatch.setattr(youtube_public, "get_recent_videos", lambda cid: parse_feed(FEED))
    return calls


def test_add_channel_without_any_key_uses_public_source(auth_client, fake_public):
    r = auth_client.post("/api/channels", json={"query": "@testlearn", "is_mine": True})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["data_source"] == "public"
    assert body["summary"]["has_data"] is True
    detail = auth_client.get(f"/api/channels/{body['id']}").json()
    assert detail["analytics"]["shorts"]["count"] == 1
    assert detail["analytics"]["long_form"]["count"] == 1
    assert fake_public == [("handle", "@testlearn")]


def test_falls_back_to_public_when_all_keys_fail(auth_client, fake_public, monkeypatch):
    auth_client.post("/api/keys", json={"provider": "youtube", "key": "AIzaFAKEFAKEFAKE"})

    def quota(*_a, **_k):
        raise ProviderError("quota", "quotaExceeded")

    monkeypatch.setattr(youtube, "get_channel", quota)
    r = auth_client.post("/api/channels", json={"query": "@testlearn"})
    assert r.status_code == 201 and r.json()["data_source"] == "public"
    key = auth_client.get("/api/keys").json()[0]
    assert key["status"] == "rate_limited"


def test_api_key_preferred_when_it_works(auth_client, fake_public, monkeypatch):
    auth_client.post("/api/keys", json={"provider": "youtube", "key": "AIzaGOODGOODGOOD"})
    monkeypatch.setattr(youtube, "get_channel", lambda key, t, v: {
        "youtube_id": "UCbbbbbbbbbbbbbbbbbbbbbb", "title": "Via API", "uploads_playlist": None})
    r = auth_client.post("/api/channels", json={"query": "@viaapi"})
    assert r.status_code == 201 and r.json()["data_source"] == "api"
    assert fake_public == []  # public source never touched


def test_clear_error_when_both_sources_fail(auth_client, monkeypatch):
    def boom(*_a):
        raise PublicFetchError("YouTube returned HTTP 429")

    monkeypatch.setattr(youtube_public, "get_channel", boom)
    r = auth_client.post("/api/channels", json={"query": "@x"})
    assert r.status_code == 502
    assert "no YouTube API key" in r.json()["detail"] and "HTTP 429" in r.json()["detail"]
