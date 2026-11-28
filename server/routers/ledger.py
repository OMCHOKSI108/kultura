"""
Kultura Usage Ledger & Energy Accounting Router
- Exposes historical ledger entries for GPU energy & electricity costs.
- Enforces strict RBAC: Standard users see ONLY their own records.
- Provides Overhead Pool statistics and per-model cost-per-1M tokens metrics.
"""

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime

from database import get_db
from models import UserModel, UsageLedgerModel
from services.auth import get_current_user
from services.joule_meter import joule_meter

router = APIRouter(prefix="/api/ledger", tags=["ledger"])


@router.get("")
async def get_usage_ledger(
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    user_id: Optional[str] = Query(None),
    api_key_id: Optional[str] = Query(None),
    model: Optional[str] = Query(None),
    provider: Optional[str] = Query(None),
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Query usage ledger entries with pagination, filters, and summary totals.
    RBAC: Standard users only see their own usage. Admins can view all.
    """
    stmt = select(UsageLedgerModel)

    # Enforce RBAC user isolation
    if current_user.role != "admin":
        target_user_id = current_user.id
    else:
        target_user_id = user_id

    if target_user_id:
        stmt = stmt.where(UsageLedgerModel.user_id == target_user_id)
    if api_key_id:
        stmt = stmt.where(UsageLedgerModel.api_key_id == api_key_id)
    if model:
        stmt = stmt.where(UsageLedgerModel.model == model)
    if provider:
        stmt = stmt.where(UsageLedgerModel.provider == provider)

    # Count total matching rows
    subq = stmt.subquery()
    count_stmt = select(func.count()).select_from(subq)
    total_count = (await db.execute(count_stmt)).scalar() or 0

    # Summary aggregations from subquery columns
    sum_stmt = select(
        func.sum(subq.c.energy_j),
        func.sum(subq.c.cost),
        func.sum(subq.c.total_tokens),
        func.count(subq.c.id).filter(subq.c.method == "measured"),
        func.count(subq.c.id).filter(subq.c.method == "estimated"),
    ).select_from(subq)
    sum_res = (await db.execute(sum_stmt)).one()
    tot_energy, tot_cost, tot_tokens, measured_cnt, estimated_cnt = sum_res

    # Paginate and order by newest
    stmt = stmt.order_by(desc(UsageLedgerModel.created_at)).offset((page - 1) * limit).limit(limit)
    rows = (await db.execute(stmt)).scalars().all()

    items = [
        {
            "id": r.id,
            "request_id": r.request_id,
            "user_id": r.user_id,
            "api_key_id": r.api_key_id,
            "session_id": r.session_id,
            "provider": r.provider,
            "model": r.model,
            "prompt_tokens": r.prompt_tokens,
            "completion_tokens": r.completion_tokens,
            "total_tokens": r.total_tokens,
            "duration_ms": r.duration_ms,
            "energy_j": r.energy_j,
            "idle_share_j": r.idle_share_j,
            "cost": r.cost,
            "tariff_snapshot": r.tariff_snapshot,
            "method": r.method,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]

    return {
        "items": items,
        "total": total_count,
        "page": page,
        "limit": limit,
        "summary": {
            "total_energy_j": round(tot_energy or 0.0, 2),
            "total_cost": round(tot_cost or 0.0, 6),
            "total_tokens": int(tot_tokens or 0),
            "currency": joule_meter.currency,
            "measured_count": int(measured_cnt or 0),
            "estimated_count": int(estimated_cnt or 0),
        },
    }


@router.get("/overhead")
async def get_overhead_pool(
    current_user: UserModel = Depends(get_current_user),
):
    """
    Returns organization idle energy and overhead pool metrics.
    """
    return joule_meter.get_overhead_pool_summary()


@router.get("/models/cost-per-1m")
async def get_cost_per_1m_tokens(
    current_user: UserModel = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Calculates actual recorded cost per 1M tokens per model based on ledger entries.
    Formula: (Total Cost / Total Tokens) * 1,000,000
    """
    stmt = (
        select(
            UsageLedgerModel.model,
            UsageLedgerModel.provider,
            func.count(UsageLedgerModel.id).label("request_count"),
            func.sum(UsageLedgerModel.total_tokens).label("total_tokens"),
            func.sum(UsageLedgerModel.energy_j).label("total_energy_j"),
            func.sum(UsageLedgerModel.cost).label("total_cost"),
        )
        .group_by(UsageLedgerModel.model, UsageLedgerModel.provider)
        .order_by(desc("total_cost"))
    )

    rows = (await db.execute(stmt)).all()
    models_breakdown = []
    for r in rows:
        tokens = r.total_tokens or 0
        cost = r.total_cost or 0.0
        energy = r.total_energy_j or 0.0
        cost_per_1m = (cost / tokens * 1000000.0) if tokens > 0 else 0.0
        joules_per_token = (energy / tokens) if tokens > 0 else 0.0

        models_breakdown.append(
            {
                "model": r.model,
                "provider": r.provider,
                "request_count": r.request_count,
                "total_tokens": tokens,
                "total_energy_j": round(energy, 2),
                "total_cost": round(cost, 6),
                "cost_per_1m_tokens": round(cost_per_1m, 4),
                "joules_per_token": round(joules_per_token, 4),
                "currency": joule_meter.currency,
            }
        )

    return {"models": models_breakdown}
