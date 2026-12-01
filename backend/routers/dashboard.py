"""Overview numbers for the dashboard home page."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..models import ApiKey, Channel, User
from ..services.analytics import analyze_channel
from ..services.providers import CATEGORIES
from ..services.router import is_available

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("")
def overview(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    channels = db.query(Channel).filter(Channel.user_id == user.id).all()
    keys = db.query(ApiKey).filter(ApiKey.user_id == user.id).all()

    mine = next((c for c in channels if c.is_mine), None)
    my_stats = None
    if mine:
        a = analyze_channel(mine)
        my_stats = {
            "id": mine.id, "title": mine.title, "thumbnail_url": mine.thumbnail_url,
            "subscribers": mine.subscribers, "total_views": mine.total_views, "video_count": mine.video_count,
            "median_views": a.get("median_views", 0), "uploads_per_week": a.get("uploads_per_week", 0),
            "engagement_rate": a.get("engagement_rate", 0), "best_weekday": a.get("best_weekday"),
            "timeline": a.get("timeline", [])[-30:],
        }

    # Top outliers across all tracked channels = proof of what "booms" in the niche
    outliers = []
    comparison = []
    for c in channels:
        a = analyze_channel(c)
        for o in a.get("outliers", [])[:5]:
            outliers.append({**o, "channel_id": c.id, "channel_title": c.title})
        comparison.append({
            "id": c.id, "title": c.title, "is_mine": c.is_mine, "subscribers": c.subscribers,
            "median_views": a.get("median_views", 0), "uploads_per_week": a.get("uploads_per_week", 0),
            "engagement_rate": a.get("engagement_rate", 0),
        })
    outliers.sort(key=lambda x: x["boom_score"], reverse=True)

    key_summary = {
        "total": len(keys),
        "available": sum(1 for k in keys if is_available(k)[0]),
        "youtube": sum(1 for k in keys if k.provider == "youtube"),
        "ai": sum(1 for k in keys if k.provider in CATEGORIES["text"]),
        "image": sum(1 for k in keys if k.provider in CATEGORIES["image"]),
    }
    db.commit()
    return {
        "user": {"name": user.name},
        "my_channel": my_stats,
        "channel_count": len(channels),
        "competitor_count": sum(1 for c in channels if not c.is_mine),
        "keys": key_summary,
        "top_outliers": outliers[:8],
        "comparison": comparison,
    }
