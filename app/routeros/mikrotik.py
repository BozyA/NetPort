"""Real RouterOS client backed by the RouterOS-api library."""
from __future__ import annotations

from typing import Any

from .base import RouterClient, RouterError

try:
    import routeros_api
    from routeros_api.exceptions import RouterOsApiError, RouterOsApiConnectionError
except ImportError:  # pragma: no cover
    routeros_api = None
    RouterOsApiError = RouterOsApiConnectionError = Exception


class MikrotikClient(RouterClient):
    backend = "mikrotik"

    def __init__(
        self,
        host: str,
        username: str,
        password: str = "",
        port: int = 8728,
        use_ssl: bool = False,
    ) -> None:
        if routeros_api is None:
            raise RouterError(
                "RouterOS-api is not installed. Run: pip install RouterOS-api"
            )
        self._host = host
        try:
            self._pool = routeros_api.RouterOsApiPool(
                host,
                username=username,
                password=password,
                port=port,
                use_ssl=use_ssl,
                ssl_verify=False,
                plaintext_login=True,
            )
            self._api = self._pool.get_api()
        except (RouterOsApiError, RouterOsApiConnectionError, OSError) as exc:
            raise RouterError(f"Cannot connect to {host}:{port} - {exc}") from exc

    def _resource(self, path: str):
        return self._api.get_resource(path)

    def _call(self, fn, *args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except (RouterOsApiError, RouterOsApiConnectionError, OSError) as exc:
            raise RouterError(str(exc)) from exc

    # --- system ---------------------------------------------------------
    def system_resource(self) -> dict[str, Any]:
        rows = self._call(self._resource("/system/resource").get)
        return dict(rows[0]) if rows else {}

    def identity(self) -> str:
        rows = self._call(self._resource("/system/identity").get)
        return rows[0].get("name", "MikroTik") if rows else "MikroTik"

    # --- hotspot users --------------------------------------------------
    def list_users(self) -> list[dict[str, Any]]:
        return [dict(r) for r in self._call(self._resource("/ip/hotspot/user").get)]

    def add_user(self, **fields: Any) -> None:
        fields = {k: v for k, v in fields.items() if v not in (None, "")}
        self._call(self._resource("/ip/hotspot/user").add, **fields)

    def update_user(self, user_id: str, **fields: Any) -> None:
        self._call(self._resource("/ip/hotspot/user").set, id=user_id, **fields)

    def delete_user(self, user_id: str) -> None:
        self._call(self._resource("/ip/hotspot/user").remove, id=user_id)

    def set_user_enabled(self, user_id: str, enabled: bool) -> None:
        res = self._resource("/ip/hotspot/user")
        self._call(res.set, id=user_id, disabled="no" if enabled else "yes")

    # --- profiles -------------------------------------------------------
    def list_profiles(self) -> list[dict[str, Any]]:
        path = "/ip/hotspot/user/profile"
        return [dict(r) for r in self._call(self._resource(path).get)]

    # --- active sessions ------------------------------------------------
    def list_active(self) -> list[dict[str, Any]]:
        return [dict(r) for r in self._call(self._resource("/ip/hotspot/active").get)]

    def remove_active(self, active_id: str) -> None:
        self._call(self._resource("/ip/hotspot/active").remove, id=active_id)

    def close(self) -> None:
        try:
            self._pool.disconnect()
        except Exception:  # pragma: no cover
            pass
