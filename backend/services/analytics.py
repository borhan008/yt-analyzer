"""Deterministic channel analytics (no AI needed).

The "boom score" of a video = its views / the channel's median views.
A score of 3.0 means the video got 3x the channel's typical views - an outlier
worth studying. The AI features (Day 2) build on these numbers.
"""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from statistics import median

from ..models import Channel, Video

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
SHORT_MAX_SECONDS = 60
OUTLIER_THRESHOLD = 2.0


def _aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def is_short(v: Video) -> bool:
    if v.is_short is not None:
        return v.is_short
    return 0 < v.duration_seconds <= SHORT_MAX_SECONDS


def boom_score(views: int, channel_median: float) -> float:
    if channel_median <= 0:
        return 0.0
    return round(views / channel_median, 2)


def video_dict(v: Video, med: float) -> dict:
    eng = (v.likes + v.comments) / v.views if v.views else 0
    return {
        "id": v.id,
        "youtube_id": v.youtube_id,
        "title": v.title,
        "thumbnail_url": v.thumbnail_url,
        "published_at": _aware(v.published_at).isoformat() if v.published_at else None,
        "duration_seconds": v.duration_seconds,
        "is_short": is_short(v),
        "views": v.views,
        "likes": v.likes,
        "comments": v.comments,
        "engagement_rate": round(eng * 100, 2),
        "boom_score": boom_score(v.views, med),
        "url": f"https://www.youtube.com/watch?v={v.youtube_id}",
    }


def analyze_channel(channel: Channel) -> dict:
    videos = sorted(channel.videos, key=lambda v: _aware(v.published_at) or datetime.min.replace(tzinfo=timezone.utc))
    if not videos:
        return {"has_data": False, "video_count_analyzed": 0}

    views = [v.views for v in videos]
    med = float(median(views))
    now = datetime.now(timezone.utc)

    # Upload frequency over the last 90 days - or over the span the data covers, if shorter
    # (the keyless feed only has 15 videos, which may cover just a few weeks).
    dated = [_aware(v.published_at) for v in videos if v.published_at]
    span_days = min(90, max(7, (now - min(dated)).days)) if dated else 90
    recent = [d for d in dated if d >= now - timedelta(days=span_days)]
    uploads_per_week = round(len(recent) / (span_days / 7), 2)

    # Best weekday by median views
    by_day: dict[int, list[int]] = defaultdict(list)
    for v in videos:
        if v.published_at:
            by_day[_aware(v.published_at).weekday()].append(v.views)
    weekday_stats = [
        {"day": WEEKDAYS[d], "videos": len(by_day.get(d, [])),
         "median_views": int(median(by_day[d])) if by_day.get(d) else 0}
        for d in range(7)
    ]
    best_day = max(weekday_stats, key=lambda x: x["median_views"])["day"] if by_day else None

    shorts = [v for v in videos if is_short(v)]
    longs = [v for v in videos if not is_short(v) and (v.duration_seconds > 0 or v.is_short is False)]

    total_views = sum(views)
    engagement = (sum(v.likes + v.comments for v in videos) / total_views * 100) if total_views else 0

    vids = [video_dict(v, med) for v in videos]
    outliers = sorted([x for x in vids if x["boom_score"] >= OUTLIER_THRESHOLD],
                      key=lambda x: x["boom_score"], reverse=True)

    return {
        "has_data": True,
        "video_count_analyzed": len(videos),
        "median_views": int(med),
        "average_views": int(total_views / len(videos)),
        "uploads_per_week": uploads_per_week,
        "best_weekday": best_day,
        "engagement_rate": round(engagement, 2),
        "shorts": {"count": len(shorts), "median_views": int(median([v.views for v in shorts])) if shorts else 0},
        "long_form": {"count": len(longs), "median_views": int(median([v.views for v in longs])) if longs else 0},
        "weekday_stats": weekday_stats,
        "outliers": outliers[:10],
        "timeline": [{"date": x["published_at"], "views": x["views"], "title": x["title"],
                      "boom_score": x["boom_score"]} for x in vids],
        "top_videos": sorted(vids, key=lambda x: x["views"], reverse=True)[:10],
    }
