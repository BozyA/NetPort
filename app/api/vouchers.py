"""Bulk voucher generation, listing, and printing."""
from __future__ import annotations

import secrets
import string
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_admin, router_client
from ..models import AdminUser, Voucher, VoucherBatch
from ..routeros import RouterClient, RouterError
from ..routeros.manager import get_active_router
from ..schemas import VoucherGenerate

router = APIRouter(prefix="/api/vouchers", tags=["vouchers"])

_CHARSETS = {
    "lower": string.ascii_lowercase,
    "upper": string.ascii_uppercase,
    "numbers": string.digits,
    "mixed": string.ascii_letters + string.digits,
}
# Avoid visually ambiguous characters on printed vouchers.
_AMBIGUOUS = set("0O1lI")


def _gen_code(charset: str, length: int, prefix: str) -> str:
    pool = [c for c in charset if c not in _AMBIGUOUS] or list(charset)
    body = "".join(secrets.choice(pool) for _ in range(length))
    return f"{prefix}{body}"


def _batch_code() -> str:
    return datetime.now(timezone.utc).strftime("%y%m%d%H%M%S")


@router.post("/generate")
def generate(
    body: VoucherGenerate,
    db: Session = Depends(get_db),
    client: RouterClient = Depends(router_client),
    admin: AdminUser = Depends(current_admin),
):
    charset = _CHARSETS.get(body.char_type, string.ascii_lowercase)
    batch = VoucherBatch(
        batch_code=_batch_code(),
        profile=body.profile,
        comment=body.comment,
        count=0,
        price=body.price,
        created_by=admin.username,
    )
    db.add(batch)
    db.flush()

    existing: set[str] = set(db.scalars(select(Voucher.username)).all())
    created: list[Voucher] = []
    attempts = 0
    max_attempts = body.quantity * 20

    while len(created) < body.quantity and attempts < max_attempts:
        attempts += 1
        code = _gen_code(charset, body.length, body.prefix)
        if code in existing:
            continue
        username = code
        password = code if body.same_user_pass else _gen_code(charset, body.length, "")
        try:
            client.add_user(
                name=username,
                password=password,
                profile=body.profile,
                comment=f"{body.comment}|{batch.batch_code}" if body.comment else batch.batch_code,
                **({"limit-uptime": body.limit_uptime} if body.limit_uptime else {}),
            )
        except RouterError as exc:
            if "already" in str(exc).lower():
                continue
            db.rollback()
            raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc
        existing.add(code)
        voucher = Voucher(
            batch_id=batch.id,
            username=username,
            password=password,
            profile=body.profile,
            price=body.price,
            comment=body.comment,
        )
        db.add(voucher)
        created.append(voucher)

    if not created:
        db.rollback()
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Could not generate any unique vouchers"
        )

    batch.count = len(created)
    db.commit()
    db.refresh(batch)
    return {
        "ok": True,
        "batch_id": batch.id,
        "batch_code": batch.batch_code,
        "generated": len(created),
        "requested": body.quantity,
    }


@router.get("/batches")
def list_batches(
    db: Session = Depends(get_db), _: AdminUser = Depends(current_admin)
):
    batches = db.scalars(select(VoucherBatch).order_by(VoucherBatch.id.desc())).all()
    return [
        {
            "id": b.id,
            "batch_code": b.batch_code,
            "profile": b.profile,
            "comment": b.comment,
            "count": b.count,
            "price": b.price,
            "total_value": round(b.price * b.count, 2),
            "created_by": b.created_by,
            "created_at": b.created_at.isoformat(),
        }
        for b in batches
    ]


@router.get("/batches/{batch_id}")
def batch_detail(
    batch_id: int,
    db: Session = Depends(get_db),
    _: AdminUser = Depends(current_admin),
):
    batch = db.get(VoucherBatch, batch_id)
    if not batch:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Batch not found")
    router_cfg = get_active_router(db)
    return {
        "id": batch.id,
        "batch_code": batch.batch_code,
        "profile": batch.profile,
        "comment": batch.comment,
        "price": batch.price,
        "currency": router_cfg.currency if router_cfg else "$",
        "dns_name": router_cfg.dns_name if router_cfg else "",
        "vouchers": [
            {"username": v.username, "password": v.password} for v in batch.vouchers
        ],
    }


@router.delete("/batches/{batch_id}")
def delete_batch(
    batch_id: int,
    remove_from_router: bool = False,
    db: Session = Depends(get_db),
    client: RouterClient = Depends(router_client),
    _: AdminUser = Depends(current_admin),
):
    batch = db.get(VoucherBatch, batch_id)
    if not batch:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Batch not found")
    if remove_from_router:
        names = {v.username for v in batch.vouchers}
        try:
            for u in client.list_users():
                if u.get("name") in names and u.get("id"):
                    client.delete_user(u["id"])
        except RouterError as exc:
            raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc
    db.delete(batch)
    db.commit()
    return {"ok": True}
