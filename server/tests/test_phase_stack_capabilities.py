"""
Acceptance Tests for Self-Hosted AI Stack Capabilities in Kultura:
- Voice STT/TTS (/api/audio/status, /api/audio/transcribe, /api/audio/speech, /v1/audio/*)
- RAG Knowledge Base (/api/rag/status, /api/rag/documents, /api/rag/query) + RBAC isolation
- MCP Tool Gateway (/api/mcp/status, /api/mcp/tools, /api/mcp/execute) + KULTURA_OFFLINE guard
"""

import os
import sys
import uuid
from pathlib import Path
from unittest.mock import AsyncMock, patch

SERVER_DIR = Path(__file__).resolve().parent.parent
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

from httpx import AsyncClient, ASGITransport
from main import app
from database import async_session_factory
from models import UserModel
from services.auth import hash_password, create_access_token
from services.rag_service import chunk_text
from config import settings
from conftest import run_async


def test_rag_chunking():
    text = "Kultura is a self-hosted AI inference gateway. " * 40
    chunks = chunk_text(text, chunk_size=300, overlap=50)
    assert len(chunks) > 2
    assert all(len(c) <= 300 for c in chunks)


def test_rag_upload_query_and_rbac_isolation():
    uid_a = f"rag_a_{uuid.uuid4().hex[:6]}"
    uid_b = f"rag_b_{uuid.uuid4().hex[:6]}"

    async def _run():
        async with async_session_factory() as session:
            user_a = UserModel(
                id=uid_a,
                username=uid_a,
                email=f"{uid_a}@example.com",
                hashed_password=hash_password("Pass123456!"),
                role="user",
            )
            user_b = UserModel(
                id=uid_b,
                username=uid_b,
                email=f"{uid_b}@example.com",
                hashed_password=hash_password("Pass123456!"),
                role="user",
            )
            session.add_all([user_a, user_b])
            await session.commit()

        token_a = create_access_token({"sub": uid_a, "role": "user"})
        token_b = create_access_token({"sub": uid_b, "role": "user"})

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # User A uploads a document
            content = b"Kultura uses a 10 Hz NVML Joule meter to measure real GPU wattage and electricity cost."
            res_up = await client.post(
                "/api/rag/documents",
                files={"file": ("kultura_energy.txt", content, "text/plain")},
                headers={"Authorization": f"Bearer {token_a}"},
            )
            assert res_up.status_code == 200, res_up.text
            doc_id = res_up.json()["id"]
            assert res_up.json()["chunk_count"] >= 1

            # User A queries and finds the chunk
            res_qa = await client.post(
                "/api/rag/query",
                json={"query": "NVML Joule meter wattage", "top_k": 3},
                headers={"Authorization": f"Bearer {token_a}"},
            )
            assert res_qa.status_code == 200
            matches_a = res_qa.json()["matches"]
            assert len(matches_a) >= 1
            assert "NVML Joule meter" in matches_a[0]["content"]

            # User B queries and MUST NOT see User A's document
            res_qb = await client.post(
                "/api/rag/query",
                json={"query": "NVML Joule meter wattage", "top_k": 3},
                headers={"Authorization": f"Bearer {token_b}"},
            )
            assert res_qb.status_code == 200
            assert not any(m["document_id"] == doc_id for m in res_qb.json()["matches"])

            # User B tries to delete User A's document -> 403 Forbidden
            res_del_b = await client.delete(
                f"/api/rag/documents/{doc_id}",
                headers={"Authorization": f"Bearer {token_b}"},
            )
            assert res_del_b.status_code == 403

            # User A deletes own document -> 200 OK
            res_del_a = await client.delete(
                f"/api/rag/documents/{doc_id}",
                headers={"Authorization": f"Bearer {token_a}"},
            )
            assert res_del_a.status_code == 200

        async with async_session_factory() as session:
            from sqlalchemy import delete
            await session.execute(delete(UserModel).where(UserModel.id.in_([uid_a, uid_b])))
            await session.commit()

    run_async(_run())


def test_audio_endpoints_status_and_mocked_tts_stt():
    uid = f"aud_{uuid.uuid4().hex[:6]}"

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

        token = create_access_token({"sub": uid, "role": "user"})
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            res_st = await client.get("/api/audio/status", headers={"Authorization": f"Bearer {token}"})
            assert res_st.status_code == 200
            data = res_st.json()
            assert "stt" in data and "tts" in data

            with patch("services.audio_service.audio_service.transcribe_audio", new=AsyncMock(return_value={"text": "Hello Kultura"})):
                res_stt = await client.post(
                    "/v1/audio/transcriptions",
                    files={"file": ("sample.wav", b"RIFF0000", "audio/wav")},
                    headers={"Authorization": f"Bearer {token}"},
                )
                assert res_stt.status_code == 200
                assert res_stt.json()["text"] == "Hello Kultura"

            with patch("services.audio_service.audio_service.synthesize_speech", new=AsyncMock(return_value=(b"ID3MOCK", "audio/mpeg"))):
                res_tts = await client.post(
                    "/v1/audio/speech",
                    json={"input": "Hello world", "voice": "af_heart"},
                    headers={"Authorization": f"Bearer {token}"},
                )
                assert res_tts.status_code == 200
                assert res_tts.content == b"ID3MOCK"

        async with async_session_factory() as session:
            from sqlalchemy import delete
            await session.execute(delete(UserModel).where(UserModel.id == uid))
            await session.commit()

    run_async(_run())


def test_mcp_offline_mode_guard():
    uid = f"mcp_{uuid.uuid4().hex[:6]}"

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

        token = create_access_token({"sub": uid, "role": "user"})
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            orig_offline = settings.KULTURA_OFFLINE
            try:
                settings.KULTURA_OFFLINE = True
                res = await client.post(
                    "/api/mcp/execute",
                    json={"tool_name": "web_fetch", "arguments": {"url": "https://example.com"}},
                    headers={"Authorization": f"Bearer {token}"},
                )
                assert res.status_code == 403
                assert "KULTURA_OFFLINE" in res.json()["detail"]
            finally:
                settings.KULTURA_OFFLINE = orig_offline

        async with async_session_factory() as session:
            from sqlalchemy import delete
            await session.execute(delete(UserModel).where(UserModel.id == uid))
            await session.commit()

    run_async(_run())
