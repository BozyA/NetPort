"""Shared FastAPI dependencies (auth + router client)."""
from __future__ import annotations

from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import SESSION_COOKIE
from .database import get_db
from .models import AdminUser
from .routeros import RouterClient, get_router_client
from .security import read_session_token


def current_admin(
    db: Session = Depends(get_db),
    jaynet_session: str | None = Cookie(default=None),
) -> AdminUser:
    if not jaynet_session:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    username = read_session_token(jaynet_session)
    if not username:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expired")
    admin = db.scalars(select(AdminUser).where(AdminUser.username == username)).first()
    if not admin:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Unknown user")
    return admin


def router_client(db: Session = Depends(get_db)) -> RouterClient:
    client = get_router_client(db)
    try:
        yield client
    finally:
        client.close()


# Cookie param name must match SESSION_COOKIE; keep them in sync.
assert SESSION_COOKIE == "jaynet_session"
