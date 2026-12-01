"""Shared FastAPI dependencies."""
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from .config import COOKIE_NAME, IS_PROD
from .db import get_db
from .models import User
from .security import decode_token


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        auth = request.headers.get("authorization", "")
        if auth.lower().startswith("bearer "):
            token = auth[7:]
    user_id = decode_token(token) if token else None
    user = db.get(User, user_id) if user_id else None
    if not user:
        headers = None
        if request.cookies.get(COOKIE_NAME):
            # A session cookie we can't accept (expired, bad signature, user deleted): delete it, so the
            # frontend's "logged in?" check (cookie present) stays honest and can't loop /login <-> /dashboard.
            headers = {"Set-Cookie": f"{COOKIE_NAME}=; Max-Age=0; Path=/; HttpOnly; SameSite=lax"
                                     + ("; Secure" if IS_PROD else "")}
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not logged in", headers=headers)
    return user
