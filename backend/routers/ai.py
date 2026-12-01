"""AI channel analysis, comparison and video ideas."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..models import AiResult, Channel, Idea, User, iso
from ..services import ai

router = APIRouter(prefix="/api", tags=["ai"])

IDEA_KINDS = ("booming", "new", "for_you")


def result_out(r: AiResult | None) -> dict | None:
    if not r:
        return None
    return {"content": r.content, "provider": r.provider, "created_at": iso(r.created_at)}


def _cached(db: Session, user: User, kind: str, ref_id: int | None) -> AiResult | None:
    return (db.query(AiResult)
            .filter(AiResult.user_id == user.id, AiResult.kind == kind, AiResult.ref_id == ref_id)
            .order_by(AiResult.id.desc()).first())


def _save(db: Session, user: User, kind: str, ref_id: int | None, content: dict, provider: str) -> AiResult:
    db.query(AiResult).filter(AiResult.user_id == user.id, AiResult.kind == kind, AiResult.ref_id == ref_id).delete()
    r = AiResult(user_id=user.id, kind=kind, ref_id=ref_id, content=content, provider=provider)
    db.add(r)
    db.commit()
    return r


# --- Channel analysis ------------------------------------------------------

def _own_channel(db: Session, user: User, channel_id: int) -> Channel:
    c = db.get(Channel, channel_id)
    if not c or c.user_id != user.id:
        raise HTTPException(404, "Channel not found")
    return c


@router.get("/channels/{channel_id}/ai")
def get_channel_analysis(channel_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _own_channel(db, user, channel_id)
    return result_out(_cached(db, user, "channel_analysis", channel_id))


@router.post("/channels/{channel_id}/ai")
def run_channel_analysis(channel_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = _own_channel(db, user, channel_id)
    if not c.videos:
        raise HTTPException(400, "This channel has no videos to analyze yet. Refresh it first.")
    data, provider = ai.ask_json(db, user, ai.channel_analysis_prompt(ai.channel_facts(c)))
    return result_out(_save(db, user, "channel_analysis", channel_id, data, provider))


# --- Compare ---------------------------------------------------------------

@router.get("/compare")
def get_compare(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return result_out(_cached(db, user, "compare", None))


@router.post("/compare")
def run_compare(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ctx = ai.niche_context(db, user)
    if not ctx["my_channel"]:
        raise HTTPException(400, "Mark one of your channels as \"My channel\" first.")
    if not ctx["competitors"]:
        raise HTTPException(400, "Add at least one competitor channel to compare with.")
    data, provider = ai.ask_json(db, user, ai.compare_prompt(ctx))
    return result_out(_save(db, user, "compare", None, data, provider))


# --- Ideas -----------------------------------------------------------------

def idea_out(i: Idea) -> dict:
    return {
        "id": i.id, "kind": i.kind, "title": i.title, "hook": i.hook, "reason": i.reason,
        "thumbnail_concept": i.thumbnail_concept, "format": i.format, "boom_score": i.boom_score,
        "source_video": i.source_video, "status": i.status, "provider": i.provider, "created_at": iso(i.created_at),
    }


def split_counts(total: int, has_mine: bool) -> dict[str, int]:
    """Spread `total` ideas over the three kinds (booming gets the most)."""
    kinds = list(IDEA_KINDS) if has_mine else ["booming", "new"]
    weights = {"booming": 0.4, "new": 0.3, "for_you": 0.3} if has_mine else {"booming": 0.55, "new": 0.45}
    counts = {k: int(total * weights[k]) for k in kinds}
    i = 0
    while sum(counts.values()) < total:
        counts[kinds[i % len(kinds)]] += 1
        i += 1
    return counts


def _num(v, default=0.0) -> float:
    try:
        return max(0.0, min(10.0, float(v)))
    except (TypeError, ValueError):
        return default


def generate_ideas(db: Session, user: User, total: int) -> list[Idea]:
    if not ai.has_channels(db, user):
        raise HTTPException(400, "Add at least one channel first. Ideas are based on real channel data.")
    ctx = ai.niche_context(db, user)
    counts = split_counts(total, bool(ctx["my_channel"]))
    avoid = [t for (t,) in db.query(Idea.title).filter(Idea.user_id == user.id).order_by(Idea.id.desc()).limit(40)]
    data, provider = ai.ask_json(db, user, ai.ideas_prompt(ctx, counts, avoid))
    raw = data.get("ideas") if isinstance(data.get("ideas"), list) else []
    ideas = []
    for r in raw:
        if not isinstance(r, dict) or not str(r.get("title", "")).strip():
            continue
        kind = r.get("kind") if r.get("kind") in IDEA_KINDS else "new"
        ideas.append(Idea(
            user_id=user.id, kind=kind, title=str(r["title"]).strip()[:300],
            hook=str(r.get("hook") or ""), reason=str(r.get("reason") or ""),
            thumbnail_concept=str(r.get("thumbnail_concept") or ""),
            format="short" if str(r.get("format", "")).lower() == "short" else "long",
            boom_score=_num(r.get("boom_score")), source_video=(str(r["source_video"])[:500] if r.get("source_video") else None),
            provider=provider,
        ))
    if not ideas:
        raise HTTPException(502, "The AI didn't return any usable ideas. Try again.")
    db.add_all(ideas)
    db.commit()
    return ideas


class GenerateIdeasIn(BaseModel):
    count: int = Field(default=9, ge=1, le=15)


class IdeaPatch(BaseModel):
    status: str


@router.get("/ideas")
def list_ideas(status: str | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(Idea).filter(Idea.user_id == user.id)
    q = q.filter(Idea.status == status) if status else q.filter(Idea.status != "dismissed")
    return [idea_out(i) for i in q.order_by(Idea.id.desc()).limit(100)]


@router.post("/ideas/generate", status_code=201)
def create_ideas(body: GenerateIdeasIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return [idea_out(i) for i in generate_ideas(db, user, body.count)]


@router.patch("/ideas/{idea_id}")
def update_idea(idea_id: int, body: IdeaPatch, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if body.status not in ("new", "saved", "dismissed", "used"):
        raise HTTPException(400, "Invalid status")
    i = db.get(Idea, idea_id)
    if not i or i.user_id != user.id:
        raise HTTPException(404, "Idea not found")
    i.status = body.status
    db.commit()
    return idea_out(i)
