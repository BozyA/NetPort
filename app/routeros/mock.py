"""In-memory mock RouterOS client for demo mode / development.

State persists for the lifetime of the process so the UI behaves realistically
without a physical router.
"""
from __future__ import annotations

import itertools
import random
import time
from typing import Any

from .base import RouterClient, RouterError

_START = time.time()
_id_counter = itertools.count(1)


def _fmt_uptime(seconds: float) -> str:
    s = int(seconds)
    w, s = divmod(s, 604800)
    d, s = divmod(s, 86400)
    h, s = divmod(s, 3600)
    m, s = divmod(s, 60)
    parts = []
    if w:
        parts.append(f"{w}w")
    if d:
        parts.append(f"{d}d")
    parts.append(f"{h:02d}:{m:02d}:{s:02d}")
    return "".join(parts)


class _MockState:
    """Shared mutable state seeded with realistic demo data."""

    def __init__(self) -> None:
        self.profiles = [
            {"id": "*1", "name": "default", "rate-limit": "", "shared-users": "1"},
            {"id": "*2", "name": "1Hour", "rate-limit": "2M/2M", "shared-users": "1"},
            {"id": "*3", "name": "1Day", "rate-limit": "5M/5M", "shared-users": "1"},
            {"id": "*4", "name": "1Week", "rate-limit": "10M/10M", "shared-users": "2"},
            {"id": "*5", "name": "Unlimited", "rate-limit": "20M/20M", "shared-users": "3"},
        ]
        self.users: list[dict[str, Any]] = []
        self.active: list[dict[str, Any]] = []
        self._seed()

    def _seed(self) -> None:
        samples = [
            ("john", "1Day", "no", "12.4M", "98.1M"),
            ("mary", "1Week", "no", "330.2M", "1.2G"),
            ("guest01", "1Hour", "no", "2.1M", "8.4M"),
            ("guest02", "1Hour", "yes", "0", "0"),
            ("cafe-table5", "1Day", "no", "44.0M", "210.5M"),
        ]
        for name, profile, disabled, up, down in samples:
            self.users.append(
                {
                    "id": f"*{next(_id_counter):X}",
                    "name": name,
                    "password": name,
                    "profile": profile,
                    "disabled": disabled,
                    "comment": "demo",
                    "bytes-in": str(random.randint(1_000_000, 50_000_000)),
                    "bytes-out": str(random.randint(1_000_000, 200_000_000)),
                    "uptime": _fmt_uptime(random.randint(60, 90000)),
                }
            )
        # a couple of active sessions
        self.active = [
            {
                "id": f"*{next(_id_counter):X}",
                "user": "john",
                "address": "10.5.50.12",
                "mac-address": "A4:B1:C2:D3:E4:F5",
                "uptime": "00:42:13",
                "bytes-in": "12400000",
                "bytes-out": "98100000",
                "login-by": "cookie",
            },
            {
                "id": f"*{next(_id_counter):X}",
                "user": "cafe-table5",
                "address": "10.5.50.31",
                "mac-address": "B8:27:EB:11:22:33",
                "uptime": "01:05:47",
                "bytes-in": "44000000",
                "bytes-out": "210500000",
                "login-by": "http-pap",
            },
        ]


# Singleton shared state.
_STATE = _MockState()


class MockClient(RouterClient):
    backend = "mock"

    def __init__(self) -> None:
        self.state = _STATE

    def system_resource(self) -> dict[str, Any]:
        return {
            "board-name": "hAP lite (demo)",
            "version": "7.15.3 (stable)",
            "architecture-name": "smips",
            "cpu-load": str(random.randint(2, 25)),
            "uptime": _fmt_uptime(time.time() - _START + 1_209_600),
            "free-memory": str(28 * 1024 * 1024),
            "total-memory": str(64 * 1024 * 1024),
            "free-hdd-space": str(6 * 1024 * 1024),
            "total-hdd-space": str(16 * 1024 * 1024),
        }

    def identity(self) -> str:
        return "JayNet-Demo"

    def list_users(self) -> list[dict[str, Any]]:
        return [dict(u) for u in self.state.users]

    def _find_user(self, user_id: str) -> dict[str, Any]:
        for u in self.state.users:
            if u["id"] == user_id:
                return u
        raise RouterError(f"User {user_id} not found")

    def add_user(self, **fields: Any) -> None:
        name = fields.get("name")
        if any(u["name"] == name for u in self.state.users):
            raise RouterError(f"User '{name}' already exists")
        user = {
            "id": f"*{next(_id_counter):X}",
            "name": name,
            "password": fields.get("password", ""),
            "profile": fields.get("profile", "default"),
            "disabled": fields.get("disabled", "no"),
            "comment": fields.get("comment", ""),
            "limit-uptime": fields.get("limit-uptime", ""),
            "bytes-in": "0",
            "bytes-out": "0",
            "uptime": "00:00:00",
        }
        self.state.users.append(user)

    def update_user(self, user_id: str, **fields: Any) -> None:
        user = self._find_user(user_id)
        user.update({k: v for k, v in fields.items() if v is not None})

    def delete_user(self, user_id: str) -> None:
        self.state.users = [u for u in self.state.users if u["id"] != user_id]

    def set_user_enabled(self, user_id: str, enabled: bool) -> None:
        self._find_user(user_id)["disabled"] = "no" if enabled else "yes"

    def list_profiles(self) -> list[dict[str, Any]]:
        return [dict(p) for p in self.state.profiles]

    def list_active(self) -> list[dict[str, Any]]:
        return [dict(a) for a in self.state.active]

    def remove_active(self, active_id: str) -> None:
        self.state.active = [a for a in self.state.active if a["id"] != active_id]
