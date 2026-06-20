"""Dashboard summary endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_admin, router_client
from ..models import Voucher, VoucherBatch
from ..routeros import RouterClient, RouterError
from ..routeros.manager import get_active_router, is_demo_mode
from ..utils import human_bytes, is_disabled, to_int

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/summary")
def summary(
    db: Session = Depends(get_db),
    client: RouterClient = Depends(router_client),
    _: object = Depends(current_admin),
):
    demo = is_demo_mode(db)
    router_cfg = get_active_router(db)
    currency = router_cfg.currency if router_cfg else "$"

    data: dict = {
        "demo_mode": demo,
        "backend": client.backend,
        "currency": currency,
        "connected": True,
    }
    try:
        res = client.system_resource()
        users = client.list_users()
        active = client.list_active()
    except RouterError as exc:
        data.update({"connected": False, "error": str(exc)})
        return data

    total_mem = to_int(res.get("total-memory"))
    free_mem = to_int(res.get("free-memory"))
    used_mem = total_mem - free_mem

    data["router"] = {
        "identity": client.identity(),
        "board": res.get("board-name", ""),
        "version": res.get("version", ""),
        "uptime": res.get("uptime", ""),
        "cpu_load": to_int(res.get("cpu-load")),
        "mem_used": human_bytes(used_mem),
        "mem_total": human_bytes(total_mem),
        "mem_pct": round(used_mem / total_mem * 100) if total_mem else 0,
    }
    data["stats"] = {
        "total_users": len(users),
        "active_users": len(active),
        "disabled_users": sum(1 for u in users if is_disabled(u)),
    }

    # local sales/voucher figures
    total_vouchers = db.scalar(select(func.count(Voucher.id))) or 0
    total_revenue = db.scalar(select(func.coalesce(func.sum(Voucher.price), 0.0))) or 0.0
    data["sales"] = {
        "vouchers_generated": int(total_vouchers),
        "potential_revenue": round(float(total_revenue), 2),
        "batches": db.scalar(select(func.count(VoucherBatch.id))) or 0,
    }
    return data
