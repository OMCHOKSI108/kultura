#!/usr/bin/env python3
"""
Sync professional metadata, README overviews, and official logos to Docker Hub repositories:
- omchoksi/kultura
- omchoksi/kultura-gateway
- omchoksi/kultura-frontend
"""

import json
import subprocess
import urllib.request
import sys

LOGO_URL = "https://raw.githubusercontent.com/OMCHOKSI108/kultura/main/client/public/Kultura.png"
ARCH_URL = "https://raw.githubusercontent.com/OMCHOKSI108/kultura/main/docs/assets/architecture.png"
REPO_URL = "https://github.com/OMCHOKSI108/kultura"

def get_dockerhub_token():
    cred_proc = subprocess.run(
        ["docker-credential-pass", "get"],
        input=b"https://index.docker.io/v1/\n",
        capture_output=True,
        check=True
    )
    creds = json.loads(cred_proc.stdout)
    username = creds["Username"]
    secret = creds["Secret"]

    login_url = "https://hub.docker.com/v2/users/login/"
    req = urllib.request.Request(
        login_url,
        data=json.dumps({"username": username, "password": secret}).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))["token"]

# ── 1. Gateway Overview ──
GATEWAY_DESC = "Hardened Local Multi-Provider AI Inference Gateway, NVML Joule Meter, VRAM Manager & RBAC"
GATEWAY_README = f"""<p align="center">
  <a href="{REPO_URL}"><img src="{LOGO_URL}" alt="Kultura Logo" width="380" /></a>
</p>

<h2 align="center">Kultura AI Gateway Orchestrator</h2>

<p align="center">
  <strong>Hardened Local Multi-Provider AI Inference Gateway, NVML Joule Meter, Zero-Waste VRAM Manager & Strict RBAC.</strong>
</p>

<p align="center">
  <a href="https://hub.docker.com/r/omchoksi/kultura-gateway"><img src="https://img.shields.io/docker/pulls/omchoksi/kultura-gateway?color=blue&logo=docker" alt="Docker Pulls"></a>
  <a href="{REPO_URL}"><img src="https://img.shields.io/badge/License-Apache_2.0-blue.svg" alt="License"></a>
  <a href="https://fastapi.tiangolo.com"><img src="https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white" alt="FastAPI"></a>
  <a href="https://www.python.org"><img src="https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white" alt="Python"></a>
  <a href="https://developer.nvidia.com/cuda-zone"><img src="https://img.shields.io/badge/NVIDIA-CUDA_12%2F13-76B900?logo=nvidia&logoColor=white" alt="CUDA"></a>
</p>

---

### Architecture & Placement

<p align="center">
  <img src="{ARCH_URL}" alt="Kultura Architecture Overview" width="100%" />
</p>

The **Kultura Gateway** is the core backend orchestrator for Kultura. It runs as an unprivileged, non-root microservice (`kultura:10001`) managing local GPU memory, hardware power meters, tenant databases, and model providers.

### Core Capabilities

- **Zero-Waste VRAM Manager**: Enforces mutual-exclusion model loading. Unloads preceding models and frees VRAM to prevent GPU Out-Of-Memory (OOM) errors on consumer hardware (e.g. 4GB - 16GB GPUs).
- **High-Frequency NVML Joule Meter**: Queries physical GPU sensors at 10 Hz with trapezoidal integration ($E = \\int (P(t) - P_{{idle}}) dt$). Accurately attributes active compute Joules and electricity cost per user and API key.
- **Strict RBAC & Tenant Isolation**: Standard users can load local models for inference and generate API keys; model downloads, administrative observability, and cross-user data remain strictly protected.
- **Prometheus `/metrics` Exposition**: Exposes `kultura_gpu_power_watts{{method="measured"}}`, `kultura_idle_overhead_joules_total`, and `kultura_gpu_idle_baseline_watts` for enterprise Grafana monitoring.
- **Air-Gapped Offline Mode (`KULTURA_OFFLINE=true`)**: Completely prevents outbound web calls for sensitive and classified on-premise environments.
- **Docker Socket Security Proxy**: Interacts safely with container runtimes via `tecnativa/docker-socket-proxy` without exposing root `/var/run/docker.sock`.

### Quick Start with Docker Compose

Add to your `docker-compose.yml`:

```yaml
services:
  gateway:
    image: omchoksi/kultura-gateway:latest
    container_name: kultura-gateway
    restart: unless-stopped
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql+asyncpg://kultura:kultura@db:5432/kultura
      - MODELS_DIR=/models
      - DOCKER_HOST=tcp://docker-socket-proxy:2375
      - TARIFF_PER_KWH=0.15
      - CURRENCY=USD
      - KULTURA_OFFLINE=false
    devices:
      - /dev/nvidia0:/dev/nvidia0
      - /dev/nvidiactl:/dev/nvidiactl
      - /dev/nvidia-uvm:/dev/nvidia-uvm
    volumes:
      - ./models:/models
      - /usr/bin/nvidia-smi:/usr/bin/nvidia-smi:ro
      - /usr/lib/x86_64-linux-gnu/libnvidia-ml.so.1:/usr/lib/x86_64-linux-gnu/libnvidia-ml.so.1:ro
```

### Links & Documentation
- **GitHub Repository**: [{REPO_URL}]({REPO_URL})
- **Issue Tracker**: [{REPO_URL}/issues]({REPO_URL}/issues)
"""

# ── 2. Frontend Overview ──
FRONTEND_DESC = "Next.js 16 Web UI for Kultura AI Gateway with Thinking Traces, Switching & Telemetry"
FRONTEND_README = f"""<p align="center">
  <a href="{REPO_URL}"><img src="{LOGO_URL}" alt="Kultura Logo" width="380" /></a>
</p>

<h2 align="center">Kultura Web UI (Next.js 16)</h2>

<p align="center">
  <strong>Modern, Responsive Web UI for Local Multi-Provider AI Inference with Reasoning Traces and Energy Telemetry.</strong>
</p>

<p align="center">
  <a href="https://hub.docker.com/r/omchoksi/kultura-frontend"><img src="https://img.shields.io/docker/pulls/omchoksi/kultura-frontend?color=blue&logo=docker" alt="Docker Pulls"></a>
  <a href="{REPO_URL}"><img src="https://img.shields.io/badge/License-Apache_2.0-blue.svg" alt="License"></a>
  <a href="https://nextjs.org"><img src="https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white" alt="Next.js"></a>
  <a href="https://react.dev"><img src="https://img.shields.io/badge/React-19-149ECA?logo=react&logoColor=white" alt="React"></a>
  <a href="https://tailwindcss.com"><img src="https://img.shields.io/badge/Tailwind_CSS-3.4-38B2AC?logo=tailwindcss&logoColor=white" alt="Tailwind CSS"></a>
</p>

---

### Overview

The **Kultura Frontend** provides a sleek, enterprise-grade interface built with **Next.js 16 (App Router)** and **React 19**. It communicates seamlessly with the Kultura Gateway via Server-Sent Events (SSE) streaming and HttpOnly secure cookie authentication.

### Core Features

- **Collapsible Deep Reasoning Traces**: Automatically parses and renders `<think>...</think>` tokens with live elapsed counters and token metrics for deep-reasoning models (DeepSeek R1, Qwen 2.5 Max).
- **Energy & Financial Cost Chip**: Each message displays real-time compute telemetry:
  ```text
  ⚡ [J] energy · [cost] · [tok/s] · TTFT [ms] ⓘ
  ```
  Clicking the chip opens an interactive popover showing the exact formula, local tariff ($/kWh), calibrated idle baseline (W), and a verified **MEASURED** vs **ESTIMATED** hardware badge.
- **Admin Energy & Cost Ledger**: Complete tenant-wide dashboard summarizing total Joules consumed, cumulative electricity spend, idle pool allocation, and measured cost per 1M tokens per model.
- **Multi-Engine Switching**: Dynamic switching across Ollama, llama.cpp, KoboldCpp, LM Studio, and Jan.
- **Hugging Face Model Hub Explorer**: Search, filter by architecture/quantization, and download GGUF models directly within the UI.
- **Strict Non-Root Container**: Production image runs on Alpine Linux with an unprivileged `nextjs:1001` user account.

### Quick Start with Docker Compose

Add to your `docker-compose.yml`:

```yaml
services:
  frontend:
    image: omchoksi/kultura-frontend:latest
    container_name: kultura-frontend
    restart: unless-stopped
    ports:
      - "3000:3000"
    environment:
      - NEXT_PUBLIC_SERVER_URL=http://localhost:8000
      - NEXT_PUBLIC_CLIENT_URL=http://localhost:3000
```

### Links & Documentation
- **GitHub Repository**: [{REPO_URL}]({REPO_URL})
- **Issue Tracker**: [{REPO_URL}/issues]({REPO_URL}/issues)
"""

# ── 3. Kultura All-In-One / Main Overview ──
KULTURA_DESC = "Hardened Local Multi-Provider AI Inference Gateway & Web UI with Zero-Waste VRAM Management"
KULTURA_README = f"""<p align="center">
  <a href="{REPO_URL}"><img src="{LOGO_URL}" alt="Kultura Logo" width="420" /></a>
</p>

<h2 align="center">Kultura: Self-Hosted Private AI Gateway</h2>

<p align="center">
  <strong>Run a secure, private AI inference gateway on your GPU machine with real hardware GPU-time and electricity cost accounting per user and API key.</strong>
</p>

<p align="center">
  <a href="https://hub.docker.com/r/omchoksi/kultura"><img src="https://img.shields.io/docker/pulls/omchoksi/kultura?color=blue&logo=docker" alt="Docker Pulls"></a>
  <a href="{REPO_URL}"><img src="https://img.shields.io/badge/License-Apache_2.0-blue.svg" alt="License"></a>
  <a href="https://nextjs.org"><img src="https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white" alt="Next.js"></a>
  <a href="https://fastapi.tiangolo.com"><img src="https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white" alt="FastAPI"></a>
  <a href="https://www.postgresql.org"><img src="https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white" alt="PostgreSQL"></a>
  <a href="https://developer.nvidia.com/cuda-zone"><img src="https://img.shields.io/badge/NVIDIA-CUDA_12%2F13-76B900?logo=nvidia&logoColor=white" alt="CUDA"></a>
</p>

---

### System Architecture

<p align="center">
  <img src="{ARCH_URL}" alt="Kultura System Architecture Diagram" width="100%" />
</p>

### Quick Start Options

#### Option A: Standalone Single Container (`docker run`)
Run the all-in-one standalone container directly on any machine with NVIDIA GPU:

```bash
docker run -d \\
  --name kultura \\
  --gpus all \\
  -p 3000:3000 \\
  -p 8000:8000 \\
  -v kultura_models:/models \\
  omchoksi/kultura:latest
```

Open **`http://localhost:3000`** in your browser.

#### Option B: Multi-Container Architecture (`docker compose`)
For organizations deploying with isolated microservice boundaries:

```bash
# 1. Download official docker-compose.yml
curl -sSL https://raw.githubusercontent.com/OMCHOKSI108/kultura/main/docker-compose.yml -o docker-compose.yml

# 2. Launch the stack
docker compose up -d
```

### Key Capabilities

1. **Hardware-Accurate Joule Meter**: Sub-millisecond trapezoidal integration of GPU wattage via NVML (~10 Hz sampling). Accurately separates active inference from idle baseline energy.
2. **Zero-Waste VRAM Manager**: Single-gateway mutual exclusion evicts idle models, preventing VRAM contention and OOM failures.
3. **OpenAI-Compatible `/v1` Endpoint**: Issue developer API keys (`kult_...`) to connect Cursor, Claude Code, Continue, Aider, and Cline.
4. **Strict Private RBAC**: Cookie-based HttpOnly JWT sessions with double-submit CSRF protection (`X-CSRF-Token`).
5. **Air-Gapped Offline Ready (`KULTURA_OFFLINE=true`)**: Guaranteed zero outbound calls for private or confidential deployments.
6. **Prometheus Metrics**: Built-in `/metrics` endpoint exporting GPU power draw, cumulative idle energy, and cost metrics.

### Component Images

| Container | Image | Purpose |
| :--- | :--- | :--- |
| **Gateway** | [`omchoksi/kultura-gateway:latest`](https://hub.docker.com/r/omchoksi/kultura-gateway) | Core API, NVML Joule Meter & VRAM Orchestrator |
| **Web UI** | [`omchoksi/kultura-frontend:latest`](https://hub.docker.com/r/omchoksi/kultura-frontend) | Next.js 16 Chat UI & Energy Cost Dashboard |
| **Whisper STT** | [`omchoksi/kultura-whisper:latest`](https://hub.docker.com/r/omchoksi/kultura-whisper) | First-party Speech-to-Text (`faster-whisper`) |
| **Kokoro TTS** | [`omchoksi/kultura-kokoro:latest`](https://hub.docker.com/r/omchoksi/kultura-kokoro) | First-party Text-to-Speech (`espeak-ng` + `ffmpeg`) |
| **Embeddings** | [`omchoksi/kultura-embeddings:latest`](https://hub.docker.com/r/omchoksi/kultura-embeddings) | First-party ONNX Embeddings (`BAAI/bge-small-en-v1.5`) |
| **Docling Parser** | [`omchoksi/kultura-docling:latest`](https://hub.docker.com/r/omchoksi/kultura-docling) | First-party PDF, DOCX, XLSX, HTML to Markdown parser |
| **MCP Gateway** | [`omchoksi/kultura-mcp:latest`](https://hub.docker.com/r/omchoksi/kultura-mcp) | First-party Model Context Protocol tool gateway |
| **Database** | `pgvector/pgvector:pg16` | Relational + vector persistence for users, sessions, RAG & ledger |
| **Socket Proxy** | `tecnativa/docker-socket-proxy:latest` | Hardened, restricted Docker daemon proxy |

### Links & Documentation
- **GitHub Repository**: [{REPO_URL}]({REPO_URL})
- **Documentation & Architecture Guide**: [{REPO_URL}#architecture-overview]({REPO_URL}#architecture-overview)
- **Issue Tracker & Feature Requests**: [{REPO_URL}/issues]({REPO_URL}/issues)
"""

def _sidecar_readme(repo: str, title: str, subtitle: str, port: int, endpoints: str, env_vars: str, profile: str) -> str:
    return f"""<p align="center">
  <a href="{REPO_URL}"><img src="{LOGO_URL}" alt="Kultura Logo" width="340" /></a>
</p>

<h2 align="center">{title}</h2>

<p align="center">
  <strong>{subtitle}</strong>
</p>

<p align="center">
  <a href="https://hub.docker.com/r/omchoksi/{repo}"><img src="https://img.shields.io/docker/pulls/omchoksi/{repo}?color=blue&logo=docker" alt="Docker Pulls"></a>
  <a href="{REPO_URL}"><img src="https://img.shields.io/badge/License-Apache_2.0-blue.svg" alt="License"></a>
  <a href="https://www.python.org"><img src="https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white" alt="Python"></a>
  <a href="https://fastapi.tiangolo.com"><img src="https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white" alt="FastAPI"></a>
</p>

---

### Overview

`omchoksi/{repo}` is a first-party, non-root (`kultura:10001`) microservice in the **Kultura Self-Hosted AI Stack** (`docker-services/`). It includes a built-in `HEALTHCHECK` and standardized OCI image labels.

### Endpoints (Port `{port}`)

{endpoints}

### Environment Variables

{env_vars}

### Quick Start with Kultura Compose

```bash
docker compose --profile {profile} up -d
```

Or run standalone:

```bash
docker run -d --name {repo} -p {port}:{port} omchoksi/{repo}:latest
```

### Links & Documentation
- **GitHub Repository**: [{REPO_URL}]({REPO_URL})
- **Issue Tracker**: [{REPO_URL}/issues]({REPO_URL}/issues)
"""

WHISPER_DESC = "First-party OpenAI-compatible Speech-to-Text server (faster-whisper) for Kultura AI"
WHISPER_README = _sidecar_readme(
    repo="kultura-whisper",
    title="Kultura Whisper STT",
    subtitle="First-party OpenAI-compatible Speech-to-Text microservice powered by faster-whisper (CTranslate2).",
    port=9000,
    endpoints="- `GET /health` — Health probe\n- `POST /v1/audio/transcriptions` — Transcribe uploaded audio (`webm`, `wav`, `mp3`, `m4a`) to text",
    env_vars="- `WHISPER_MODEL` (default: `base`)\n- `WHISPER_DEVICE` (default: `auto`)\n- `WHISPER_COMPUTE_TYPE` (default: `int8`)\n- `WHISPER_CACHE_DIR` (default: `/var/lib/whisper`)",
    profile="voice",
)

KOKORO_DESC = "First-party OpenAI-compatible Text-to-Speech server for Kultura AI"
KOKORO_README = _sidecar_readme(
    repo="kultura-kokoro",
    title="Kultura Speech TTS",
    subtitle="First-party OpenAI-compatible Text-to-Speech microservice for Kultura AI.",
    port=8880,
    endpoints="- `GET /health` — Health probe\n- `POST /v1/audio/speech` — Synthesize text to `mp3`, `wav`, or `ogg` audio with speed control",
    env_vars="- Runs 100% offline with zero external model downloads required.",
    profile="voice",
)

EMBEDDINGS_DESC = "First-party OpenAI-compatible ONNX embeddings server (BAAI/bge-small-en-v1.5) for Kultura RAG"
EMBEDDINGS_README = _sidecar_readme(
    repo="kultura-embeddings",
    title="Kultura ONNX Embeddings",
    subtitle="First-party OpenAI-compatible vector embeddings microservice powered by FastEmbed + ONNX Runtime.",
    port=8000,
    endpoints="- `GET /health` — Health probe\n- `POST /v1/embeddings` — Generate dense embeddings for single strings or batches",
    env_vars="- `EMBEDDING_MODEL` (default: `BAAI/bge-small-en-v1.5`)\n- `FASTEMBED_CACHE_PATH` (default: `/var/lib/embeddings`)",
    profile="rag",
)

DOCLING_DESC = "First-party PDF, DOCX, XLSX & HTML to Markdown document parser for Kultura RAG"
DOCLING_README = _sidecar_readme(
    repo="kultura-docling",
    title="Kultura Document Parser",
    subtitle="First-party lightweight document-to-Markdown conversion microservice for Kultura RAG.",
    port=5001,
    endpoints="- `GET /health` — Health probe\n- `POST /v1alpha/convert/file` — Convert `.pdf`, `.docx`, `.xlsx`, `.html`, `.md`, `.txt` files into structured Markdown",
    env_vars="- Stateless and air-gap friendly; no external API calls.",
    profile="rag",
)

MCP_DESC = "First-party Model Context Protocol (MCP) JSON-RPC 2.0 tool gateway for Kultura AI"
MCP_README = _sidecar_readme(
    repo="kultura-mcp",
    title="Kultura MCP Tool Gateway",
    subtitle="First-party Model Context Protocol (MCP) server exposing sandboxed workspace, math, time, and fetch tools.",
    port=3000,
    endpoints="- `GET /health` — Health probe\n- `GET /tools` — Discover available MCP tools\n- `POST /mcp` — JSON-RPC 2.0 `tools/list` and `tools/call`",
    env_vars="- `MCP_WORKSPACE_DIR` (default: `/workspace`)\n- Outbound `web_fetch` tool is automatically blocked by Kultura Gateway when `KULTURA_OFFLINE=true`.",
    profile="mcp",
)

REPOS = [
    {"name": "kultura-gateway", "desc": GATEWAY_DESC, "readme": GATEWAY_README},
    {"name": "kultura-frontend", "desc": FRONTEND_DESC, "readme": FRONTEND_README},
    {"name": "kultura", "desc": KULTURA_DESC, "readme": KULTURA_README},
    {"name": "kultura-whisper", "desc": WHISPER_DESC, "readme": WHISPER_README},
    {"name": "kultura-kokoro", "desc": KOKORO_DESC, "readme": KOKORO_README},
    {"name": "kultura-embeddings", "desc": EMBEDDINGS_DESC, "readme": EMBEDDINGS_README},
    {"name": "kultura-docling", "desc": DOCLING_DESC, "readme": DOCLING_README},
    {"name": "kultura-mcp", "desc": MCP_DESC, "readme": MCP_README},
]

def main():
    print("🔑 Authenticating with Docker Hub API...")
    token = get_dockerhub_token()
    print("✓ Successfully authenticated with Docker Hub!")

    for repo_info in REPOS:
        repo_name = repo_info["name"]
        print(f"\n📦 Updating omchoksi/{repo_name}...")

        url = f"https://hub.docker.com/v2/repositories/omchoksi/{repo_name}/"
        payload = {
            "description": repo_info["desc"][:100],
            "full_description": repo_info["readme"]
        }

        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json"
            },
            method="PATCH"
        )

        try:
            with urllib.request.urlopen(req) as resp:
                if resp.status == 200:
                    print(f"  ✓ omchoksi/{repo_name} updated successfully! (Status 200)")
                else:
                    print(f"  ⚠ omchoksi/{repo_name} returned status: {resp.status}")
        except Exception as e:
            print(f"  ✗ Failed to update omchoksi/{repo_name}: {e}")

if __name__ == "__main__":
    main()
