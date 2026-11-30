"""
Phase 2 Acceptance Tests — Economics Curve, Break-Even u*, and Per-API-Key Monthly Budget 429
"""

import sys
import uuid
from pathlib import Path

SERVER_DIR = Path(__file__).resolve().parent.parent
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

from httpx import AsyncClient, ASGITransport
from sqlalchemy import delete

from main import app
from database import async_session_factory
from models import UserModel, ApiKeyModel, UsageLedgerModel
from services.auth import hash_password, create_access_token, hash_api_key
from conftest import run_async


def test_economics_curve_and_breakeven_math():
    """Verify monotonic cost/1M curve and break-even utilization u* calculation."""
    from services.economics import compute_economics_curve

    result = compute_economics_curve(
        gpu_capex_usd=1500.0,
        gpu_lifetime_hours=17520.0,
        idle_power_w=25.0,
        active_power_w=120.0,
        tariff_per_kwh=0.15,
        tokens_per_sec=40.0,
        cloud_price_per_1m=5.00,
    )

    curve = result["curve"]
    assert len(curve) >= 10
    # Cost per 1M tokens must decrease as utilization increases
    costs = [pt["local_cost_per_1m"] for pt in curve]
    assert costs[0] > costs[-1]
    assert result["break_even_utilization_pct"] is not None
    assert 0.0 < result["break_even_utilization_pct"] <= 100.0


def test_economics_endpoint_rbac_admin_only():
    """Verify GET /api/ledger/economics is restricted to Admin (403 for standard user)."""
    uid_user = f"econ_u_{uuid.uuid4().hex[:6]}"
    uid_admin = f"econ_a_{uuid.uuid4().hex[:6]}"

    async def _run():
        async with async_session_factory() as session:
            session.add_all([
                UserModel(
                    id=uid_user,
                    username=uid_user,
                    email=f"{uid_user}@example.com",
                    hashed_password=hash_password("Pass123456!"),
                    role="user",
                ),
                UserModel(
                    id=uid_admin,
                    username=uid_admin,
                    email=f"{uid_admin}@example.com",
                    hashed_password=hash_password("Pass123456!"),
                    role="admin",
                ),
            ])
            await session.commit()

        user_tok = create_access_token({"sub": uid_user, "role": "user"})
        admin_tok = create_access_token({"sub": uid_admin, "role": "admin"})

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            res_u = await client.get("/api/ledger/economics", headers={"Authorization": f"Bearer {user_tok}"})
            assert res_u.status_code == 403

            res_a = await client.get("/api/ledger/economics", headers={"Authorization": f"Bearer {admin_tok}"})
            assert res_a.status_code == 200
            data = res_a.json()
            assert "curve" in data
            assert "break_even_utilization_pct" in data
            assert "current_utilization_pct" in data
            assert "cloud_price_per_1m" in data
            assert data["method"] in ("measured", "estimated")

        async with async_session_factory() as session:
            await session.execute(delete(UserModel).where(UserModel.id.in_([uid_user, uid_admin])))
            await session.commit()

    run_async(_run())


def test_api_key_monthly_budget_returns_429_when_exceeded():
    """Verify an API key with monthly_budget_usd exceeded returns HTTP 429 on /v1/chat/completions."""
    from services.auth import generate_api_key
    uid = f"bgt_u_{uuid.uuid4().hex[:6]}"
    key_id = str(uuid.uuid4())
    raw_key, key_prefix, hashed_key = generate_api_key()

    async def _run():
        async with async_session_factory() as session:
            session.add(
                UserModel(
                    id=uid,
                    username=uid,
                    email=f"{uid}@example.com",
                    hashed_password=hash_password("Pass123456!"),
                    role="user",
                )
            )
            await session.commit()

            session.add(
                ApiKeyModel(
                    id=key_id,
                    user_id=uid,
                    key_name="Budget Capped Key",
                    key_prefix=key_prefix,
                    hashed_key=hashed_key,
                    is_active=True,
                    monthly_budget_usd=0.01,
                )
            )
            await session.commit()

            # Insert ledger spend exceeding 0.01 in the current month
            session.add(
                UsageLedgerModel(
                    request_id=f"req_bgt_{uuid.uuid4().hex[:8]}",
                    user_id=uid,
                    api_key_id=key_id,
                    provider="ollama",
                    model="qwen3.5:4b",
                    prompt_tokens=100,
                    completion_tokens=200,
                    total_tokens=300,
                    duration_ms=1000.0,
                    energy_j=50.0,
                    idle_share_j=10.0,
                    cost=0.025,
                    tariff_snapshot=0.15,
                    method="estimated",
                )
            )
            await session.commit()

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            res = await client.post(
                "/v1/chat/completions",
                json={"model": "qwen3.5:4b", "messages": [{"role": "user", "content": "hi"}]},
                headers={"Authorization": f"Bearer {raw_key}"},
            )
            assert res.status_code == 429, f"Expected 429, got {res.status_code}: {res.text}"
            assert "budget" in res.json()["detail"].lower()

        async with async_session_factory() as session:
            await session.execute(delete(UsageLedgerModel).where(UsageLedgerModel.user_id == uid))
            await session.execute(delete(ApiKeyModel).where(ApiKeyModel.id == key_id))
            await session.execute(delete(UserModel).where(UserModel.id == uid))
            await session.commit()

    run_async(_run())
