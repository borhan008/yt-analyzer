"""Weekly plan: choose how many videos, pick AI suggestions, generate & save scripts, track progress.

Scripts are generated one item per request (POST /items/{id}/generate) so each call stays well
inside Vercel's function time limit, and the UI can show progress as each script finishes.
"""
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..models import Channel, Idea, User, WeeklyItem, WeeklyPlan, iso
from ..services import ai
from ..services.errors import AllProvidersFailed
from .ai import generate_ideas, idea_out

router = APIRouter(prefix="/api/weekly", tags=["weekly"])

STATUSES = ("planned", "scripted", "done")


def monday(d: date | None = None) -> date:
    d = d or datetime.now(timezone.utc).date()
    return d - timedelta(days=d.weekday())


class ScriptOptions(BaseModel):
    length: str = Field(default="10", pattern="^(short|5|10|15)$")
    tone: str = Field(default="engaging and clear", max_length=60)
    language: str = Field(default="English", max_length=40)
    audience: str = Field(default="", max_length=120)
    hook: bool = True
    broll: bool = True
    cta: bool = True
    notes: str = Field(default="", max_length=500)


class SuggestIn(BaseModel):
    count: int = Field(ge=1, le=7)


class CreatePlanIn(BaseModel):
    count: int = Field(ge=1, le=7)
    idea_ids: list[int] = Field(min_length=1, max_length=7)
    options: ScriptOptions = ScriptOptions()
    week_start: date | None = None


class ItemPatch(BaseModel):
    status: str


def item_out(i: WeeklyItem, full: bool = False) -> dict:
    out = {
        "id": i.id, "plan_id": i.plan_id, "position": i.position, "kind": i.kind, "title": i.title,
        "hook": i.hook, "status": i.status, "has_script": bool(i.script), "error": i.error,
        "done_at": iso(i.done_at),
    }
    if full:
        out.update({"reason": i.reason, "script": i.script, "title_options": i.title_options,
                    "thumbnail_concept": i.thumbnail_concept, "description": i.description,
                    "tags": i.tags, "provider": i.provider})
    return out


def plan_out(p: WeeklyPlan) -> dict:
    done = sum(1 for i in p.items if i.status == "done")
    scripted = sum(1 for i in p.items if i.script)
    return {
        "id": p.id, "week_start": p.week_start.isoformat(), "week_end": (p.week_start + timedelta(days=6)).isoformat(),
        "target_count": p.target_count, "options": p.script_options, "created_at": iso(p.created_at),
        "is_current": p.week_start == monday(),
        "progress": {"done": done, "scripted": scripted, "total": len(p.items),
                     "percent": round(done / len(p.items) * 100) if p.items else 0},
        "items": [item_out(i) for i in p.items],
    }


def _own_plan(db: Session, user: User, plan_id: int) -> WeeklyPlan:
    p = db.get(WeeklyPlan, plan_id)
    if not p or p.user_id != user.id:
        raise HTTPException(404, "Plan not found")
    return p


def _own_item(db: Session, user: User, item_id: int) -> WeeklyItem:
    i = db.get(WeeklyItem, item_id)
    if not i or i.plan.user_id != user.id:
        raise HTTPException(404, "Video not found")
    return i


@router.post("/suggestions")
def suggestions(body: SuggestIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """More candidates than needed (count + 3), grouped as booming / new / for_you."""
    return [idea_out(i) for i in generate_ideas(db, user, min(body.count + 3, 10))]


@router.get("")
def list_plans(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    plans = db.query(WeeklyPlan).filter(WeeklyPlan.user_id == user.id).order_by(WeeklyPlan.week_start.desc(),
                                                                                  WeeklyPlan.id.desc()).all()
    return [plan_out(p) for p in plans]


@router.post("", status_code=201)
def create_plan(body: CreatePlanIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if len(body.idea_ids) > body.count:
        raise HTTPException(400, f"You chose {body.count} videos this week but selected {len(body.idea_ids)} ideas.")
    ideas = db.query(Idea).filter(Idea.user_id == user.id, Idea.id.in_(body.idea_ids)).all()
    by_id = {i.id: i for i in ideas}
    if len(by_id) != len(set(body.idea_ids)):
        raise HTTPException(404, "Some selected ideas were not found")
    plan = WeeklyPlan(user_id=user.id, week_start=monday(body.week_start), target_count=body.count,
                      script_options=body.options.model_dump())
    for pos, idea_id in enumerate(body.idea_ids):
        idea = by_id[idea_id]
        idea.status = "used"
        plan.items.append(WeeklyItem(idea_id=idea.id, position=pos, kind=idea.kind, title=idea.title,
                                     hook=idea.hook, reason=idea.reason, thumbnail_concept=idea.thumbnail_concept))
    db.add(plan)
    db.commit()
    return plan_out(plan)


@router.get("/{plan_id}")
def get_plan(plan_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return plan_out(_own_plan(db, user, plan_id))


@router.delete("/{plan_id}")
def delete_plan(plan_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(_own_plan(db, user, plan_id))
    db.commit()
    return {"ok": True}


@router.get("/items/{item_id}")
def get_item(item_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    i = _own_item(db, user, item_id)
    return {**item_out(i, full=True), "options": i.plan.script_options, "week_start": i.plan.week_start.isoformat()}


@router.post("/items/{item_id}/generate")
def generate_script(item_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Generate (or regenerate) the script for one video and save it."""
    i = _own_item(db, user, item_id)
    mine = db.query(Channel).filter(Channel.user_id == user.id, Channel.is_mine.is_(True)).first()
    video = {"title": i.title, "hook": i.hook, "why_it_could_work": i.reason, "thumbnail_idea": i.thumbnail_concept}
    try:
        data, provider = ai.ask_json(db, user, ai.script_prompt(video, i.plan.script_options or {},
                                                                mine.title if mine else None))
    except AllProvidersFailed as exc:
        i.error = str(exc)[:300]
        db.commit()
        raise
    script = data.get("script")
    if not isinstance(script, str) or len(script.strip()) < 50:
        i.error = "The AI returned an empty script"
        db.commit()
        raise HTTPException(502, "The AI returned an empty script. Try again.")
    i.script = script.strip()
    i.title_options = [str(t) for t in data.get("title_options", []) if t][:5]
    i.thumbnail_concept = str(data.get("thumbnail_concept") or i.thumbnail_concept)
    i.description = str(data.get("description") or "")
    i.tags = [str(t) for t in data.get("tags", []) if t][:15]
    i.provider = provider
    i.error = None
    if i.status == "planned":
        i.status = "scripted"
    db.commit()
    return {**item_out(i, full=True), "options": i.plan.script_options, "week_start": i.plan.week_start.isoformat()}


@router.patch("/items/{item_id}")
def update_item(item_id: int, body: ItemPatch, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if body.status not in STATUSES:
        raise HTTPException(400, f"Status must be one of {', '.join(STATUSES)}")
    i = _own_item(db, user, item_id)
    i.status = body.status
    i.done_at = datetime.now(timezone.utc) if body.status == "done" else None
    db.commit()
    return plan_out(i.plan)
