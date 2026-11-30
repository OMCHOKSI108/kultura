<p align="center">
  <img src="assets/Kultura.png" alt="Kultura AI Logo" width="320" />
</p>

# Kultura AI Inference Gateway

**Kultura** is a hardened, self-hosted AI inference gateway and workspace built for organizations running private LLMs on consumer or enterprise NVIDIA GPUs.

Run one command on your GPU machine to get a private AI workspace, an OpenAI-compatible `/v1` API for coding agents, and **real hardware GPU-time + electricity cost accounting** per user and per API key.

---

## System Architecture

![Kultura System Architecture](assets/architecture.png)

Kultura connects a **Next.js 16** web interface (`client/`) to a **FastAPI** Gateway Orchestrator (`server/`) backed by **PostgreSQL 16 + pgvector**.

### Core Pillars

1. **Zero-Waste VRAM Mutual Exclusion**: Ensures only one local inference engine/model occupies GPU VRAM at a time, automatically evicting idle models after a configurable TTL (default: 10 minutes) to prevent OOM crashes.
2. **10 Hz Hardware NVML Joule Meter**: Samples physical GPU wattage via NVIDIA NVML, integrates active energy via the trapezoidal rule, subtracts calibrated idle baseline wattage, and attributes exact electricity cost to every request.
3. **All-in-One Capabilities**:
   - **5 Inference Engines**: Ollama, llama.cpp, KoboldCpp, LM Studio, and Jan.
   - **Voice (STT & TTS)**: Whisper speech-to-text and Kokoro text-to-speech.
   - **Private RAG**: `pgvector`-backed document indexing with Docling PDF/DOCX parsing and TEI embeddings.
   - **MCP Tools**: Model Context Protocol tool gateway with air-gap enforcement.
4. **Strict RBAC & Privacy**: HttpOnly JWT cookies with double-submit CSRF tokens, per-user session & knowledge base isolation, non-root containers, restricted Docker socket proxy, and `KULTURA_OFFLINE=true` air-gapped mode.

---

## Web Workspace Preview

![Kultura Chat Interface](assets/chatarea.png)

![Kultura New Chat & Provider Switching](assets/newchatarea.png)
