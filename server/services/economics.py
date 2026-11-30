"""
Kultura Economics & Per-Key Budget Service (Phase 2)
- Computes cost per 1M tokens vs. utilization % curve and break-even utilization u*.
- Enforces monthly USD spend caps per API key with HTTP 429.
"""

from datetime import datetime
from typing import Optional
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models import ApiKeyModel, UsageLedgerModel


def compute_economics_curve(
    gpu_capex_usd: float,
    gpu_lifetime_hours: float,
    idle_power_w: float,
    active_power_w: float,
    tariff_per_kwh: float,
    tokens_per_sec: float,
    cloud_price_per_1m: float,
) -> dict:
    """
    Model local cost per 1M tokens as a function of GPU utilization u in [5%, 100%].
    """
    safe_tps = max(1.0, tokens_per_sec)
    safe_life = max(1.0, gpu_lifetime_hours)
    safe_active_w = max(idle_power_w, active_power_w)

    capex_per_hr = max(0.0, gpu_capex_usd) / safe_life
    idle_elec_per_hr = (max(0.0, idle_power_w) / 1000.0) * max(0.0, tariff_per_kwh)
    fixed_hourly_cost = capex_per_hr + idle_elec_per_hr

    active_delta_kw = max(0.0, safe_active_w - idle_power_w) / 1000.0
    active_hourly_cost_at_100 = active_delta_kw * max(0.0, tariff_per_kwh)
    tokens_per_hr_at_100 = safe_tps * 3600.0
    active_cost_per_1m = (active_hourly_cost_at_100 / tokens_per_hr_at_100) * 1_000_000.0

    curve = []
    for pct in range(5, 105, 5):
        u = pct / 100.0
        tokens_hr = tokens_per_hr_at_100 * u
        hourly_cost = fixed_hourly_cost + active_hourly_cost_at_100 * u
        local_cost_per_1m = (hourly_cost / tokens_hr) * 1_000_000.0
        curve.append({
            "utilization_pct": pct,
            "local_cost_per_1m": round(local_cost_per_1m, 4),
            "cloud_cost_per_1m": round(cloud_price_per_1m, 4),
        })

    break_even_pct: Optional[float] = None
    margin = cloud_price_per_1m - active_cost_per_1m
    if margin > 0 and fixed_hourly_cost > 0:
        u_star = ((fixed_hourly_cost / tokens_per_hr_at_100) * 1_000_000.0) / margin
        if 0.0 < u_star <= 1.0:
            break_even_pct = round(u_star * 100.0, 2)

    return {
        "curve": curve,
        "break_even_utilization_pct": break_even_pct,
        "fixed_hourly_cost_usd": round(fixed_hourly_cost, 6),
        "active_cost_per_1m_usd": round(active_cost_per_1m, 4),
        "cloud_price_per_1m": round(cloud_price_per_1m, 4),
    }


async def get_api_key_month_spend(db: AsyncSession, api_key_id: str) -> float:
    """Return total USD spend recorded in usage_ledger for api_key_id in the current UTC month."""
    month_start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    stmt = select(func.coalesce(func.sum(UsageLedgerModel.cost), 0.0)).where(
        UsageLedgerModel.api_key_id == api_key_id,
        UsageLedgerModel.created_at >= month_start,
    )
    res = await db.execute(stmt)
    return float(res.scalar() or 0.0)


async def enforce_api_key_budget(db: AsyncSession, api_key_id: Optional[str]) -> None:
    """Raise HTTP 429 if the request uses an API key whose monthly_budget_usd is exhausted."""
    if not api_key_id:
        return
    stmt = select(ApiKeyModel).where(ApiKeyModel.id == api_key_id)
    res = await db.execute(stmt)
    key_obj = res.scalar_one_or_none()
    if not key_obj or not key_obj.monthly_budget_usd or key_obj.monthly_budget_usd <= 0:
        return

    spend = await get_api_key_month_spend(db, api_key_id)
    if spend >= key_obj.monthly_budget_usd:
        raise HTTPException(
            status_code=429,
            detail=(
                f"API key monthly budget exceeded: ${spend:.4f} spent of "
                f"${key_obj.monthly_budget_usd:.4f} limit."
            ),
        )
