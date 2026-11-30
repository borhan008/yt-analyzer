"""Register / login / logout / current user."""
import re

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from ..config import COOKIE_NAME, IS_PROD, JWT_EXPIRE_DAYS
from ..db import get_db
from ..deps import get_current_user
from ..models import User
from ..security import create_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str = Field(max_length=255)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        v = v.strip().lower()
        if not EMAIL_RE.match(v):
            raise ValueError("Enter a valid email")
        return v


class LoginIn(BaseModel):
    email: str
    password: str


def user_out(u: User) -> dict:
    return {"id": u.id, "name": u.name, "email": u.email, "created_at": u.created_at.isoformat()}


def _set_session(resp: Response, user: User) -> None:
    resp.set_cookie(
        COOKIE_NAME, create_token(user.id),
        max_age=JWT_EXPIRE_DAYS * 86400, httponly=True, secure=IS_PROD, samesite="lax", path="/",
    )


@router.post("/register", status_code=201)
def register(body: RegisterIn, resp: Response, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == body.email).first():
        raise HTTPException(409, "An account with this email already exists")
    user = User(name=body.name.strip(), email=body.email, password_hash=hash_password(body.password))
    db.add(user)
    db.commit()
    _set_session(resp, user)
    return user_out(user)


@router.post("/login")
def login(body: LoginIn, resp: Response, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email.strip().lower()).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Wrong email or password")
    _set_session(resp, user)
    return user_out(user)


@router.post("/logout")
def logout(resp: Response):
    resp.delete_cookie(COOKIE_NAME, path="/")
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return user_out(user)
