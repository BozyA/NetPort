"""Abstract interface every RouterOS client implementation must provide."""
from __future__ import annotations

import abc
from typing import Any


class RouterError(Exception):
    """Raised when a router operation fails."""


class RouterClient(abc.ABC):
    """A thin, hotspot-focused facade over RouterOS."""

    backend: str = "base"

    # --- system ---------------------------------------------------------
    @abc.abstractmethod
    def system_resource(self) -> dict[str, Any]:
        """Return CPU/memory/uptime/version info."""

    @abc.abstractmethod
    def identity(self) -> str:
        ...

    # --- hotspot users --------------------------------------------------
    @abc.abstractmethod
    def list_users(self) -> list[dict[str, Any]]:
        ...

    @abc.abstractmethod
    def add_user(self, **fields: Any) -> None:
        ...

    @abc.abstractmethod
    def update_user(self, user_id: str, **fields: Any) -> None:
        ...

    @abc.abstractmethod
    def delete_user(self, user_id: str) -> None:
        ...

    @abc.abstractmethod
    def set_user_enabled(self, user_id: str, enabled: bool) -> None:
        ...

    # --- profiles -------------------------------------------------------
    @abc.abstractmethod
    def list_profiles(self) -> list[dict[str, Any]]:
        ...

    # --- active sessions ------------------------------------------------
    @abc.abstractmethod
    def list_active(self) -> list[dict[str, Any]]:
        ...

    @abc.abstractmethod
    def remove_active(self, active_id: str) -> None:
        ...

    # --- lifecycle ------------------------------------------------------
    def close(self) -> None:  # pragma: no cover - optional
        pass

    def __enter__(self) -> "RouterClient":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
