"""Authentication endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import SESSION_COOKIE, SESSION_MAX_AGE
from ..database import get_db
from ..deps import current_admin
from ..models import AdminUser
from ..schemas import LoginRequest, PasswordChange
from ..security import create_session_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login")
def login(body: LoginRequest, response: Response, db: Session = Depends(get_db)):
    admin = db.scalars(
        select(AdminUser).where(AdminUser.username == body.username)
    ).first()
    if not admin or not verify_password(body.password, admin.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid username or password")
    token = create_session_token(admin.username)
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=SESSION_MAX_AGE,
        httponly=True,
        samesite="lax",
    )
    return {"ok": True, "username": admin.username}


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(SESSION_COOKIE)
    return {"ok": True}


@router.get("/me")
def me(admin: AdminUser = Depends(current_admin)):
    return {"username": admin.username}


@router.post("/password")
def change_password(
    body: PasswordChange,
    admin: AdminUser = Depends(current_admin),
    db: Session = Depends(get_db),
):
    if not verify_password(body.current_password, admin.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is incorrect")
    admin.password_hash = hash_password(body.new_password)
    db.commit()
    return {"ok": True}
