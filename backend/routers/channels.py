"""Add / sync / list / analyze YouTube channels."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..models import Channel, User, Video
from ..services import youtube
from ..services.analytics import analyze_channel
from ..services.errors import ProviderError
from ..services.router import run_with_fallback

router = APIRouter(prefix="/api/channels", tags=["channels"])

MAX_CHANNELS = 25


class ChannelIn(BaseModel):
    query: str = Field(min_length=1, max_length=300, description="URL, @handle or channel ID")
    is_mine: bool = False


class ChannelPatch(BaseModel):
    is_mine: bool


def channel_out(c: Channel, with_summary: bool = True) -> dict:
    out = {
        "id": c.id,
        "youtube_id": c.youtube_id,
        "is_mine": c.is_mine,
        "title": c.title,
        "handle": c.handle,
        "description": c.description,
        "thumbnail_url": c.thumbnail_url,
        "country": c.country,
        "subscribers": c.subscribers,
        "total_views": c.total_views,
        "video_count": c.video_count,
        "published_at": c.published_at.isoformat() if c.published_at else None,
        "last_synced_at": c.last_synced_at.isoformat() if c.last_synced_at else None,
        "url": f"https://www.youtube.com/channel/{c.youtube_id}",
    }
    if with_summary:
        a = analyze_channel(c)
        out["summary"] = {k: a.get(k) for k in
                          ("has_data", "median_views", "average_views", "uploads_per_week",
                           "best_weekday", "engagement_rate")}
        out["summary"]["outlier_count"] = len(a.get("outliers", []))
    return out


def _sync(db: Session, user: User, channel: Channel) -> None:
    """Fetch the latest channel stats and recent videos (uses YouTube keys with fallback)."""
    def task(_provider: str, key: str):
        info = youtube.get_channel(key, "id", channel.youtube_id)
        vids = youtube.get_recent_videos(key, info["uploads_playlist"]) if info["uploads_playlist"] else []
        return info, vids

    (info, vids), _ = run_with_fallback(db, user, "youtube", task)

    for field, value in info.items():
        setattr(channel, field, value)
    existing = {v.youtube_id: v for v in channel.videos}
    for data in vids:
        v = existing.get(data["youtube_id"])
        if v is None:
            channel.videos.append(Video(**data))
        else:
            for field, value in data.items():
                setattr(v, field, value)
    channel.last_synced_at = datetime.now(timezone.utc)
    db.commit()


def _own(db: Session, user: User, channel_id: int) -> Channel:
    c = db.get(Channel, channel_id)
    if not c or c.user_id != user.id:
        raise HTTPException(404, "Channel not found")
    return c


@router.get("")
def list_channels(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    chans = db.query(Channel).filter(Channel.user_id == user.id).order_by(Channel.is_mine.desc(), Channel.id).all()
    return [channel_out(c) for c in chans]


@router.post("", status_code=201)
def add_channel(body: ChannelIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if db.query(Channel).filter(Channel.user_id == user.id).count() >= MAX_CHANNELS:
        raise HTTPException(400, f"You can track up to {MAX_CHANNELS} channels")
    try:
        lookup_type, value = youtube.parse_channel_input(body.query)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc

    def lookup(_provider: str, key: str):
        try:
            return youtube.get_channel(key, lookup_type, value)
        except ProviderError as err:
            if err.kind == "bad_request":  # channel not found: not the key's fault, stop here
                raise HTTPException(404, err.message) from err
            raise

    info, _ = run_with_fallback(db, user, "youtube", lookup)
    dup = db.query(Channel).filter(Channel.user_id == user.id, Channel.youtube_id == info["youtube_id"]).first()
    if dup:
        raise HTTPException(409, f"You already added {dup.title}")

    if body.is_mine:  # only one "my channel"
        db.query(Channel).filter(Channel.user_id == user.id).update({Channel.is_mine: False})
    channel = Channel(user_id=user.id, youtube_id=info["youtube_id"], title=info["title"], is_mine=body.is_mine)
    db.add(channel)
    db.commit()
    _sync(db, user, channel)
    return channel_out(channel)


@router.get("/{channel_id}")
def get_channel(channel_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = _own(db, user, channel_id)
    return {**channel_out(c, with_summary=False), "analytics": analyze_channel(c)}


@router.patch("/{channel_id}")
def update_channel(channel_id: int, body: ChannelPatch, user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)):
    c = _own(db, user, channel_id)
    if body.is_mine:
        db.query(Channel).filter(Channel.user_id == user.id).update({Channel.is_mine: False})
    c.is_mine = body.is_mine
    db.commit()
    return channel_out(c)


@router.post("/{channel_id}/refresh")
def refresh_channel(channel_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = _own(db, user, channel_id)
    _sync(db, user, c)
    return channel_out(c)


@router.delete("/{channel_id}")
def delete_channel(channel_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(_own(db, user, channel_id))
    db.commit()
    return {"ok": True}
