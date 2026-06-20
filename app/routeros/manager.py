"""Decides which RouterOS client to hand out, based on stored settings."""
from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import AppSetting, RouterConfig
from .base import RouterClient, RouterError
from .mock import MockClient
from .mikrotik import MikrotikClient

DEMO_SETTING_KEY = "demo_mode"


def is_demo_mode(db: Session) -> bool:
    setting = db.get(AppSetting, DEMO_SETTING_KEY)
    if setting is None:
        return True  # default to demo until a router is configured
    return setting.value == "1"


def set_demo_mode(db: Session, enabled: bool) -> None:
    setting = db.get(AppSetting, DEMO_SETTING_KEY)
    if setting is None:
        setting = AppSetting(key=DEMO_SETTING_KEY, value="1" if enabled else "0")
        db.add(setting)
    else:
        setting.value = "1" if enabled else "0"
    db.commit()


def get_active_router(db: Session) -> RouterConfig | None:
    return db.scalars(
        select(RouterConfig).where(RouterConfig.is_active == True).limit(1)  # noqa: E712
    ).first()


def get_router_client(db: Session) -> RouterClient:
    """Return a connected client. Falls back to mock in demo mode."""
    if is_demo_mode(db):
        return MockClient()
    router = get_active_router(db)
    if router is None:
        return MockClient()
    return MikrotikClient(
        host=router.host,
        username=router.username,
        password=router.password,
        port=router.port,
        use_ssl=router.use_ssl,
    )


def test_router_config(cfg: RouterConfig) -> dict[str, Any]:
    """Attempt a live connection and return identity/resource info."""
    client = MikrotikClient(
        host=cfg.host,
        username=cfg.username,
        password=cfg.password,
        port=cfg.port,
        use_ssl=cfg.use_ssl,
    )
    try:
        res = client.system_resource()
        return {
            "ok": True,
            "identity": client.identity(),
            "board": res.get("board-name", ""),
            "version": res.get("version", ""),
        }
    finally:
        client.close()
