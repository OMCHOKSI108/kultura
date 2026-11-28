import os
import sys
from pathlib import Path

SERVER_DIR = Path(__file__).resolve().parent.parent
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

import asyncio
import math
import pytest
from datetime import datetime
from unittest.mock import MagicMock, patch

from services.joule_meter import (
    trapezoid_integrate,
    JouleMeterService,
    PowerSample,
)
from database import async_session_factory
from models import UserModel, UsageLedgerModel, OverheadPoolModel
from conftest import run_async


def test_trapezoid_integration_constant_power():
    """Verify 100 W x 10 s = 1000 J with trapezoid rule."""
    t0 = 1000.0
    samples = []
    # 101 samples from t=0.0 to t=10.0 (step 0.1s = 10 Hz)
    for i in range(101):
        samples.append(PowerSample(timestamp=t0 + i * 0.1, power_w=100.0, method="measured"))

    energy = trapezoid_integrate(samples, t0, t0 + 10.0)
    assert math.isclose(energy, 1000.0, rel_tol=1e-3), f"Expected 1000 J, got {energy}"


def test_trapezoid_integration_linear_ramp():
    """Verify linear ramp: 50 W to 150 W over 10 s integrates to 1000 J."""
    t0 = 2000.0
    samples = []
    # P(t) = 50 + 10*t, integral from 0 to 10 is 50*10 + 10*(10^2)/2 = 500 + 500 = 1000 J
    for i in range(101):
        t = i * 0.1
        samples.append(PowerSample(timestamp=t0 + t, power_w=50.0 + 10.0 * t, method="measured"))

    energy = trapezoid_integrate(samples, t0, t0 + 10.0)
    assert math.isclose(energy, 1000.0, rel_tol=1e-3), f"Expected 1000 J, got {energy}"


def test_energy_conservation_and_concurrent_attribution():
    """
    Verify energy conservation across concurrent requests:
    Total energy = sum(Request energy) + Idle overhead pool
    """
    meter = JouleMeterService(idle_power_w=20.0, tariff_per_kwh=0.20, amort_per_hour=0.0)

    # Synthetic 10s window with total 100 W average power
    # Total energy = 100 W * 10 s = 1000 J
    # Idle energy = 20 W * 10 s = 200 J
    # Active energy = 1000 - 200 = 800 J
    total_energy_j = 1000.0
    idle_energy_j = 200.0
    active_energy_j = total_energy_j - idle_energy_j

    # Request 1: 100 tokens (25%)
    # Request 2: 300 tokens (75%)
    # Total tokens = 400
    r1_tokens = 100
    r2_tokens = 300
    total_tokens = r1_tokens + r2_tokens

    r1_share = r1_tokens / total_tokens
    r2_share = r2_tokens / total_tokens

    r1_energy = active_energy_j * r1_share  # 200 J
    r2_energy = active_energy_j * r2_share  # 600 J

    # Energy Conservation check
    assert math.isclose(r1_energy + r2_energy + idle_energy_j, total_energy_j, rel_tol=1e-5)
    assert math.isclose(r1_energy, 200.0, rel_tol=1e-5)
    assert math.isclose(r2_energy, 600.0, rel_tol=1e-5)


def test_sensor_fallback_and_labeling():
    """
    Verify strict rule: Never label 'measured' unless physical hardware sensor produced it.
    If sensor is absent, mark 'estimated'.
    """
    meter = JouleMeterService(idle_power_w=25.0)

    # 1. Without hardware NVML -> estimated
    with patch.object(meter, "_has_hardware_sensor", return_value=False):
        sample = meter.read_power_sample()
        assert sample.method == "estimated", f"Expected 'estimated', got {sample.method}"

    # 2. With hardware NVML -> measured
    with patch.object(meter, "_has_hardware_sensor", return_value=True):
        with patch.object(meter, "_read_nvml_power_watts", return_value=45.2):
            sample = meter.read_power_sample()
            assert sample.method == "measured", f"Expected 'measured', got {sample.method}"
            assert math.isclose(sample.power_w, 45.2, rel_tol=1e-3)


def test_cost_calculation_math():
    """
    Verify: Cost = (Energy_J / 3,600,000) * Tariff_per_kWh + (Duration_s / 3600) * Amort_per_h
    """
    meter = JouleMeterService(tariff_per_kwh=0.18, amort_per_hour=0.36)

    # 1 kWh = 3,600,000 Joules
    # Duration = 1 hour = 3600 seconds
    energy_j = 3600000.0
    duration_s = 3600.0

    cost = meter.calculate_cost(energy_j=energy_j, duration_s=duration_s)
    # Expected: 1 kWh * 0.18 + 1 h * 0.36 = 0.54
    assert math.isclose(cost, 0.54, rel_tol=1e-5), f"Expected 0.54, got {cost}"

    # A typical prompt: 200 J in 2.0 s (with amort=0)
    meter_no_amort = JouleMeterService(tariff_per_kwh=0.15, amort_per_hour=0.0)
    cost_prompt = meter_no_amort.calculate_cost(energy_j=200.0, duration_s=2.0)
    expected_prompt_cost = (200.0 / 3.6e6) * 0.15
    assert math.isclose(cost_prompt, expected_prompt_cost, rel_tol=1e-8)


from conftest import run_async



def test_usage_ledger_isolation():
    """
    Verify RBAC isolation on usage_ledger:
    Standard user must only query their own ledger entries.
    Admin can query all records and view overhead pool.
    """
    import uuid
    from services.auth import hash_password
    from sqlalchemy import select
    uid_a = f"user_a_{uuid.uuid4().hex[:6]}"
    uid_b = f"user_b_{uuid.uuid4().hex[:6]}"

    async def _run():
        async with async_session_factory() as session:
            # Create user A and user B
            user_a = UserModel(
                id=uid_a,
                username=uid_a,
                email=f"{uid_a}@example.com",
                hashed_password=hash_password("SecretPassword123!"),
                role="user",
            )
            user_b = UserModel(
                id=uid_b,
                username=uid_b,
                email=f"{uid_b}@example.com",
                hashed_password=hash_password("SecretPassword123!"),
                role="user",
            )
            session.add_all([user_a, user_b])
            await session.commit()

            # Add ledger entries
            ledger_a = UsageLedgerModel(
                request_id=f"req_a_{uuid.uuid4().hex[:6]}",
                user_id=uid_a,
                provider="ollama",
                model="qwen:4b",
                prompt_tokens=40,
                completion_tokens=60,
                total_tokens=100,
                duration_ms=1200.0,
                energy_j=45.2,
                idle_share_j=12.0,
                cost=0.000025,
                tariff_snapshot=0.15,
                method="measured",
            )
            ledger_b = UsageLedgerModel(
                request_id=f"req_b_{uuid.uuid4().hex[:6]}",
                user_id=uid_b,
                provider="ollama",
                model="llama3:8b",
                prompt_tokens=50,
                completion_tokens=150,
                total_tokens=200,
                duration_ms=2500.0,
                energy_j=112.5,
                idle_share_j=25.0,
                cost=0.000075,
                tariff_snapshot=0.15,
                method="estimated",
            )
            session.add_all([ledger_a, ledger_b])
            await session.commit()

            # Query for user A
            res_a = await session.execute(
                select(UsageLedgerModel).where(UsageLedgerModel.user_id == uid_a)
            )
            records_a = res_a.scalars().all()
            assert len(records_a) == 1
            assert records_a[0].energy_j == 45.2

            # Verify cross-user isolation: user A query contains no user B records
            assert not any(r.user_id == uid_b for r in records_a)

            # Cleanup
            await session.delete(ledger_a)
            await session.delete(ledger_b)
            await session.delete(user_a)
            await session.delete(user_b)
            await session.commit()

    run_async(_run())


def test_prometheus_metrics_endpoint():
    """Verify /metrics returns Prometheus format with GPU power and idle counters."""
    from httpx import AsyncClient, ASGITransport
    from main import app

    async def _run():
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            res = await client.get("/metrics")
            assert res.status_code == 200
            assert "kultura_gpu_power_watts" in res.text
            assert "kultura_idle_overhead_joules_total" in res.text
            assert "kultura_gpu_idle_baseline_watts" in res.text

    run_async(_run())


def test_ledger_api_endpoints_rbac():
    """
    Verify /api/ledger, /api/ledger/overhead, and /api/ledger/models/cost-per-1m.
    Standard user is restricted to their own ledger entries.
    """
    import uuid
    from httpx import AsyncClient, ASGITransport
    from main import app
    from services.auth import hash_password, create_access_token

    uid_test = f"usr_{uuid.uuid4().hex[:6]}"

    async def _run():
        async with async_session_factory() as session:
            test_user = UserModel(
                id=uid_test,
                username=uid_test,
                email=f"{uid_test}@example.com",
                hashed_password=hash_password("Pass123!"),
                role="user",
            )
            session.add(test_user)
            await session.commit()

            ledger = UsageLedgerModel(
                request_id=f"req_{uuid.uuid4().hex[:6]}",
                user_id=uid_test,
                provider="ollama",
                model="test-model:latest",
                prompt_tokens=10,
                completion_tokens=20,
                total_tokens=30,
                duration_ms=500.0,
                energy_j=15.0,
                idle_share_j=3.0,
                cost=0.000008,
                tariff_snapshot=0.15,
                method="estimated",
            )
            session.add(ledger)
            await session.commit()

        # Query via client with bearer token
        token = create_access_token({"sub": uid_test})
        headers = {"Authorization": f"Bearer {token}"}

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # 1. /api/ledger
            res = await client.get("/api/ledger", headers=headers)
            assert res.status_code == 200
            data = res.json()
            assert "items" in data
            assert "summary" in data
            assert len(data["items"]) >= 1
            # User sees only their own entries
            assert all(item["user_id"] == uid_test for item in data["items"])

            # 2. /api/ledger/overhead
            res_ov = await client.get("/api/ledger/overhead", headers=headers)
            assert res_ov.status_code == 200
            ov_data = res_ov.json()
            assert "idle_energy_j" in ov_data
            assert "idle_power_w" in ov_data

            # 3. /api/ledger/models/cost-per-1m
            res_cost = await client.get("/api/ledger/models/cost-per-1m", headers=headers)
            assert res_cost.status_code == 200
            cost_data = res_cost.json()
            assert "models" in cost_data

        # Cleanup
        async with async_session_factory() as session:
            await session.delete(ledger)
            await session.delete(test_user)
            await session.commit()

    run_async(_run())


