"""Sales / usage reports derived from local voucher records."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_admin
from ..models import Voucher, VoucherBatch
from ..routeros.manager import get_active_router

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/sales")
def sales(db: Session = Depends(get_db), _: object = Depends(current_admin)):
    router_cfg = get_active_router(db)
    currency = router_cfg.currency if router_cfg else "$"

    by_profile = db.execute(
        select(
            Voucher.profile,
            func.count(Voucher.id),
            func.coalesce(func.sum(Voucher.price), 0.0),
        ).group_by(Voucher.profile)
    ).all()

    profile_rows = [
        {
            "profile": p or "(none)",
            "count": int(c),
            "value": round(float(v), 2),
        }
        for p, c, v in by_profile
    ]

    daily = db.execute(
        select(
            func.date(Voucher.created_at),
            func.count(Voucher.id),
            func.coalesce(func.sum(Voucher.price), 0.0),
        )
        .group_by(func.date(Voucher.created_at))
        .order_by(func.date(Voucher.created_at).desc())
        .limit(30)
    ).all()

    daily_rows = [
        {"date": str(d), "count": int(c), "value": round(float(v), 2)}
        for d, c, v in daily
    ]

    total_count = db.scalar(select(func.count(Voucher.id))) or 0
    total_value = db.scalar(select(func.coalesce(func.sum(Voucher.price), 0.0))) or 0.0
    total_batches = db.scalar(select(func.count(VoucherBatch.id))) or 0

    return {
        "currency": currency,
        "totals": {
            "vouchers": int(total_count),
            "value": round(float(total_value), 2),
            "batches": int(total_batches),
        },
        "by_profile": profile_rows,
        "daily": daily_rows,
    }
