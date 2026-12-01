"""Image studio, daily posts and the daily cron job."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..config import CRON_SECRET
from ..db import get_db
from ..deps import get_current_user
from ..models import ApiKey, Image, Post, User, iso
from ..services import ai, images
from ..services.errors import AllProvidersFailed
from ..services.providers import CATEGORIES

router = APIRouter(prefix="/api", tags=["content"])

SIZES = {"16:9": (1280, 720), "1:1": (1024, 1024), "9:16": (720, 1280)}
CRON_MAX_USERS = 20  # keep one cron run inside the function time limit


def image_out(i: Image | None) -> dict | None:
    if not i:
        return None
    return {"id": i.id, "prompt": i.prompt, "src": i.src, "provider": i.provider, "has_logo": i.has_logo,
            "width": i.width, "height": i.height, "created_at": iso(i.created_at)}


def make_image(db: Session, user: User, prompt: str, size: str = "16:9") -> Image:
    w, h = SIZES.get(size, SIZES["16:9"])
    r = images.generate(db, user, prompt, w, h)
    img = Image(user_id=user.id, prompt=prompt, src=r["src"], provider=r["provider"], has_logo=r["has_logo"],
                width=w, height=h)
    db.add(img)
    db.commit()
    return img


# --- Image studio ----------------------------------------------------------

class ImageIn(BaseModel):
    prompt: str = Field(min_length=3, max_length=900)
    size: str = Field(default="16:9", pattern=r"^(16:9|1:1|9:16)$")


@router.get("/images")
def list_images(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    imgs = db.query(Image).filter(Image.user_id == user.id).order_by(Image.id.desc()).limit(40).all()
    return [image_out(i) for i in imgs]


@router.post("/images", status_code=201)
def create_image(body: ImageIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return image_out(make_image(db, user, body.prompt.strip(), body.size))


@router.delete("/images/{image_id}")
def delete_image(image_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    i = db.get(Image, image_id)
    if not i or i.user_id != user.id:
        raise HTTPException(404, "Image not found")
    db.query(Post).filter(Post.image_id == i.id).update({Post.image_id: None})
    db.delete(i)
    db.commit()
    return {"ok": True}


# --- Daily posts -----------------------------------------------------------

def post_out(db: Session, p: Post) -> dict:
    return {"id": p.id, "date": p.post_date.isoformat(), "text": p.text, "hashtags": p.hashtags,
            "image_prompt": p.image_prompt, "image": image_out(db.get(Image, p.image_id) if p.image_id else None),
            "provider": p.provider, "created_at": iso(p.created_at)}


def create_daily_post(db: Session, user: User, replace: bool = False) -> Post:
    today = datetime.now(timezone.utc).date()
    existing = db.query(Post).filter(Post.user_id == user.id, Post.post_date == today).first()
    if existing and not replace:
        return existing
    if not ai.has_channels(db, user):
        raise HTTPException(400, "Add your channel first so the post fits your niche.")
    recent = [t for (t,) in db.query(Post.text).filter(Post.user_id == user.id).order_by(Post.id.desc()).limit(7)]
    data, provider = ai.ask_json(db, user, ai.post_prompt(ai.niche_context(db, user), recent, today.isoformat()))
    text = str(data.get("text") or "").strip()
    if not text:
        raise HTTPException(502, "The AI returned an empty post. Try again.")
    image_prompt = str(data.get("image_prompt") or text)[:900]
    img = make_image(db, user, image_prompt, "16:9")
    post = existing or Post(user_id=user.id, post_date=today)
    post.text = text
    post.hashtags = [str(h).lstrip("#") for h in data.get("hashtags", []) if h][:5]
    post.image_prompt = image_prompt
    post.image_id = img.id
    post.provider = provider
    post.created_at = datetime.now(timezone.utc)
    db.add(post)
    db.commit()
    return post


@router.get("/posts")
def list_posts(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    posts = db.query(Post).filter(Post.user_id == user.id).order_by(Post.post_date.desc()).limit(30).all()
    return [post_out(db, p) for p in posts]


@router.post("/posts/today")
def generate_today(replace: bool = False, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return post_out(db, create_daily_post(db, user, replace=replace))


@router.get("/cron/daily-post")
def cron_daily_post(authorization: str = Header(default=""), db: Session = Depends(get_db)):
    """Called once a day by Vercel Cron (see vercel.json). Vercel sends 'Authorization: Bearer <CRON_SECRET>'."""
    if not CRON_SECRET or authorization != f"Bearer {CRON_SECRET}":
        raise HTTPException(401, "Unauthorized")
    today = datetime.now(timezone.utc).date()
    done_ids = {uid for (uid,) in db.query(Post.user_id).filter(Post.post_date == today)}
    # users who have at least one text key and haven't got today's post yet
    candidates = (db.query(User).join(ApiKey, ApiKey.user_id == User.id)
                  .filter(ApiKey.provider.in_(CATEGORIES["text"]), ApiKey.enabled.is_(True))
                  .distinct().all())
    results = {"created": 0, "skipped": 0, "failed": 0}
    for user in [u for u in candidates if u.id not in done_ids][:CRON_MAX_USERS]:
        try:
            create_daily_post(db, user)
            results["created"] += 1
        except HTTPException:
            results["skipped"] += 1
        except AllProvidersFailed:
            results["failed"] += 1
    return results
