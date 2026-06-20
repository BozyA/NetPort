"""Hotspot users, profiles, and active sessions."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from ..deps import current_admin, router_client
from ..routeros import RouterClient, RouterError
from ..schemas import UserCreate, UserUpdate
from ..utils import human_bytes, is_disabled, to_int

router = APIRouter(prefix="/api", tags=["hotspot"], dependencies=[Depends(current_admin)])


def _handle(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except RouterError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc


# --- users --------------------------------------------------------------
@router.get("/users")
def list_users(client: RouterClient = Depends(router_client)):
    rows = _handle(client.list_users)
    out = []
    for r in rows:
        out.append(
            {
                "id": r.get("id"),
                "name": r.get("name", ""),
                "password": r.get("password", ""),
                "profile": r.get("profile", "default"),
                "comment": r.get("comment", ""),
                "disabled": is_disabled(r),
                "uptime": r.get("uptime", ""),
                "limit_uptime": r.get("limit-uptime", ""),
                "bytes_in": human_bytes(r.get("bytes-in")),
                "bytes_out": human_bytes(r.get("bytes-out")),
                "bytes_total": human_bytes(
                    to_int(r.get("bytes-in")) + to_int(r.get("bytes-out"))
                ),
            }
        )
    out.sort(key=lambda u: u["name"].lower())
    return out


@router.post("/users", status_code=status.HTTP_201_CREATED)
def create_user(body: UserCreate, client: RouterClient = Depends(router_client)):
    _handle(
        client.add_user,
        name=body.name,
        password=body.password,
        profile=body.profile,
        comment=body.comment,
        **{"limit-uptime": body.limit_uptime} if body.limit_uptime else {},
        disabled="yes" if body.disabled else "no",
    )
    return {"ok": True}


@router.patch("/users/{user_id}")
def update_user(
    user_id: str, body: UserUpdate, client: RouterClient = Depends(router_client)
):
    fields: dict = {}
    if body.password is not None:
        fields["password"] = body.password
    if body.profile is not None:
        fields["profile"] = body.profile
    if body.comment is not None:
        fields["comment"] = body.comment
    if body.limit_uptime is not None:
        fields["limit-uptime"] = body.limit_uptime
    if body.disabled is not None:
        fields["disabled"] = "yes" if body.disabled else "no"
    if not fields:
        return {"ok": True}
    _handle(client.update_user, user_id, **fields)
    return {"ok": True}


@router.delete("/users/{user_id}")
def delete_user(user_id: str, client: RouterClient = Depends(router_client)):
    _handle(client.delete_user, user_id)
    return {"ok": True}


@router.post("/users/{user_id}/toggle")
def toggle_user(
    user_id: str, enabled: bool, client: RouterClient = Depends(router_client)
):
    _handle(client.set_user_enabled, user_id, enabled)
    return {"ok": True}


# --- profiles -----------------------------------------------------------
@router.get("/profiles")
def list_profiles(client: RouterClient = Depends(router_client)):
    rows = _handle(client.list_profiles)
    return [
        {
            "id": r.get("id"),
            "name": r.get("name", ""),
            "rate_limit": r.get("rate-limit", ""),
            "shared_users": r.get("shared-users", "1"),
        }
        for r in rows
    ]


# --- active sessions ----------------------------------------------------
@router.get("/active")
def list_active(client: RouterClient = Depends(router_client)):
    rows = _handle(client.list_active)
    return [
        {
            "id": r.get("id"),
            "user": r.get("user", ""),
            "address": r.get("address", ""),
            "mac_address": r.get("mac-address", ""),
            "uptime": r.get("uptime", ""),
            "login_by": r.get("login-by", ""),
            "bytes_in": human_bytes(r.get("bytes-in")),
            "bytes_out": human_bytes(r.get("bytes-out")),
        }
        for r in rows
    ]


@router.delete("/active/{active_id}")
def disconnect_active(active_id: str, client: RouterClient = Depends(router_client)):
    _handle(client.remove_active, active_id)
    return {"ok": True}
