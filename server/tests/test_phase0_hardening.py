#!/usr/bin/env python3
"""
Phase 0 Acceptance Tests - Baseline and Hardening
Tests:
1. Health and Readiness probes (/healthz and /readyz)
2. Production default/weak password refusal guard
3. Automatic secure password generation when ADMIN_PASS is unset
4. Offline mode (KULTURA_OFFLINE=true) blocks outbound web search & Hugging Face downloads
5. Admin CLI tool for password resets via terminal command
"""

import os
import sys
import asyncio
from pathlib import Path
import pytest
from httpx import AsyncClient, ASGITransport

# Ensure server path is in sys.path
SERVER_DIR = Path(__file__).resolve().parent.parent
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

from config import settings
from main import app
from services.web_search import web_search_service
from services.auth import hash_password, verify_password


_SHARED_LOOP = None

def get_shared_loop():
    global _SHARED_LOOP
    if _SHARED_LOOP is None or _SHARED_LOOP.is_closed():
        _SHARED_LOOP = asyncio.new_event_loop()
        asyncio.set_event_loop(_SHARED_LOOP)
    return _SHARED_LOOP


def run_async(coro):
    """Run an async coroutine synchronously using the shared event loop."""
    return get_shared_loop().run_until_complete(coro)


def test_healthz_endpoint():
    """Verify /healthz returns 200 OK and liveness metadata."""
    async def _run():
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            res = await client.get("/healthz")
            assert res.status_code == 200
            data = res.json()
            assert data.get("status") == "ok"
            assert "app" in data
            assert "version" in data
    run_async(_run())


def test_readyz_endpoint():
    """Verify /readyz returns readiness state of the gateway and database."""
    async def _run():
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            res = await client.get("/readyz")
            assert res.status_code in (200, 503)
            data = res.json()
            assert "status" in data
    run_async(_run())


def test_production_weak_password_refusal():
    """Verify that in production mode, weak/default admin passwords are strictly refused."""
    from database import validate_admin_password_policy

    # Should raise RuntimeError in production mode with default or weak password
    for weak_pass in ["ucantrustme", "admin", "password", "12345678", "short"]:
        with pytest.raises(RuntimeError) as exc_info:
            validate_admin_password_policy(env="production", admin_pass=weak_pass)
        assert "Refusing to start in production mode" in str(exc_info.value)

    # Should pass in production mode with a strong password
    strong_pass = "X9#kLm9$pQrT2@vW"
    validated, is_generated = validate_admin_password_policy(env="production", admin_pass=strong_pass)
    assert validated == strong_pass
    assert is_generated is False


def test_empty_password_generates_random_secret():
    """Verify that an empty ADMIN_PASS auto-generates a secure random password."""
    from database import validate_admin_password_policy

    # In development mode, unset password generates a strong random secret
    generated, is_gen = validate_admin_password_policy(env="development", admin_pass="")
    assert len(generated) >= 16
    assert is_gen is True


def test_offline_mode_blocks_web_search(monkeypatch):
    """Verify KULTURA_OFFLINE=true disables outbound web search completely."""
    async def _run():
        monkeypatch.setattr(settings, "KULTURA_OFFLINE", True)
        results = await web_search_service.search("What is the latest AI news?")
        assert results == [], "Expected empty results without outbound requests in offline mode"
    run_async(_run())


def test_offline_mode_blocks_hub_downloads(monkeypatch):
    """Verify KULTURA_OFFLINE=true blocks Hugging Face downloads with 403 Forbidden."""
    async def _run():
        monkeypatch.setattr(settings, "KULTURA_OFFLINE", True)
        from database import async_session_factory
        from models import UserModel
        from sqlalchemy import select
        from services.auth import create_access_token

        async with async_session_factory() as session:
            stmt = select(UserModel).where(UserModel.role == "admin").limit(1)
            res = await session.execute(stmt)
            admin = res.scalar_one_or_none()
            admin_id = admin.id if admin else "mock_admin"

        token = create_access_token({"sub": admin_id, "role": "admin"})
        transport = ASGITransport(app=app)

        async with AsyncClient(transport=transport, base_url="http://test") as client:
            res = await client.post(
                "/api/hub/download",
                headers={"Authorization": f"Bearer {token}"},
                json={"repo_id": "test/model", "filename": "model.gguf", "quant": "Q4_K_M", "provider": "ollama"},
            )
            assert res.status_code == 403
            assert "Offline mode" in res.json().get("detail", "")
    run_async(_run())


def test_admin_cli_password_reset():
    """Verify admin_cli.py can reset an admin password via terminal command."""
    async def _run():
        from scripts.admin_cli import execute_password_reset
        from database import async_session_factory
        from models import UserModel
        from sqlalchemy import select

        async with async_session_factory() as session:
            stmt = select(UserModel).where(UserModel.role == "admin").limit(1)
            res = await session.execute(stmt)
            admin = res.scalar_one_or_none()
            if not admin:
                pytest.skip("No admin account present to test CLI reset on")
            admin_id = admin.id
            target_email = admin.email

        new_password = "CLI_NewSecurePassword_2026!"
        success = await execute_password_reset(email_or_username=target_email, new_password=new_password)
        assert success is True

        # Verify password updated in DB in a fresh session
        async with async_session_factory() as verify_session:
            res = await verify_session.execute(select(UserModel).where(UserModel.id == admin_id))
            refreshed = res.scalar_one()
            assert verify_password(new_password, refreshed.hashed_password)

            # Re-sync back to previous hashed password to maintain test continuity
            refreshed.hashed_password = hash_password(settings.ADMIN_PASS or "ucantrustme")
            await verify_session.commit()
    run_async(_run())


if __name__ == "__main__":
    print("Running Phase 0 validation directly...")
    pytest.main(["-v", "-s", __file__])
