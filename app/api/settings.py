"""Router connection settings and demo-mode toggle."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_admin
from ..models import RouterConfig
from ..routeros import RouterError, test_router_config
from ..routeros.manager import get_active_router, is_demo_mode, set_demo_mode
from ..schemas import RouterConfigIn

router = APIRouter(
    prefix="/api/settings", tags=["settings"], dependencies=[Depends(current_admin)]
)


def _serialize(cfg: RouterConfig | None) -> dict | None:
    if cfg is None:
        return None
    return {
        "id": cfg.id,
        "name": cfg.name,
        "host": cfg.host,
        "username": cfg.username,
        "port": cfg.port,
        "use_ssl": cfg.use_ssl,
        "dns_name": cfg.dns_name,
        "currency": cfg.currency,
        # password intentionally not returned
        "has_password": bool(cfg.password),
    }


@router.get("")
def get_settings(db: Session = Depends(get_db)):
    return {
        "demo_mode": is_demo_mode(db),
        "router": _serialize(get_active_router(db)),
    }


@router.put("/router")
def save_router(body: RouterConfigIn, db: Session = Depends(get_db)):
    cfg = get_active_router(db)
    if cfg is None:
        cfg = RouterConfig(host=body.host, username=body.username)
        db.add(cfg)
    cfg.name = body.name
    cfg.host = body.host
    cfg.username = body.username
    if body.password:  # only overwrite if a new password was provided
        cfg.password = body.password
    cfg.port = body.port
    cfg.use_ssl = body.use_ssl
    cfg.dns_name = body.dns_name
    cfg.currency = body.currency
    cfg.is_active = True
    db.commit()
    return {"ok": True, "router": _serialize(cfg)}


@router.post("/router/test")
def test_router(body: RouterConfigIn, db: Session = Depends(get_db)):
    # Use stored password if a blank one was submitted for an existing router.
    password = body.password
    if not password:
        existing = get_active_router(db)
        if existing:
            password = existing.password
    cfg = RouterConfig(
        name=body.name,
        host=body.host,
        username=body.username,
        password=password,
        port=body.port,
        use_ssl=body.use_ssl,
    )
    try:
        return test_router_config(cfg)
    except RouterError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc


@router.post("/demo-mode")
def toggle_demo(enabled: bool, db: Session = Depends(get_db)):
    set_demo_mode(db, enabled)
    return {"ok": True, "demo_mode": enabled}
