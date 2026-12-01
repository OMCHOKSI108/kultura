<h1 align="center">Kultura</h1>

<p align="center">Hardened Local Multi-Provider AI Inference Gateway & Web UI with Zero-Waste VRAM Management, Real Observability, and Strict RBAC.</p>

<p align="center">
  <a href="https://hub.docker.com/r/omchoksi/kultura"><img src="https://img.shields.io/docker/pulls/omchoksi/kultura?color=blue&logo=docker" alt="Docker Pulls"></a>
  <a href="https://hub.docker.com/r/omchoksi/kultura"><img src="https://img.shields.io/docker/image-size/omchoksi/kultura/latest" alt="Image Size"></a>
  <a href="https://www.kaggle.com/code/omchoksi04/kultura"><img src="https://img.shields.io/badge/Kaggle-Showcase-blue?logo=kaggle&logoColor=white" alt="Kaggle Showcase"></a>
  <a href="https://nextjs.org"><img src="https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white" alt="Next.js"></a>
  <a href="https://react.dev"><img src="https://img.shields.io/badge/React-19-149ECA?logo=react&logoColor=white" alt="React"></a>
  <a href="https://fastapi.tiangolo.com"><img src="https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white" alt="FastAPI"></a>
  <a href="https://www.postgresql.org"><img src="https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white" alt="PostgreSQL"></a>
  <a href="https://www.nvidia.com"><img src="https://img.shields.io/badge/NVIDIA_CUDA-12%2F13-76B900?logo=nvidia&logoColor=white" alt="CUDA"></a>
</p>

<p align="center">
  <img src="docs/assets/architecture.png" alt="Kultura AI Inference Architecture: Request Flow & Component Diagram" width="100%" />
</p>

## Architecture Overview

Kultura connects a modern **Next.js 16** frontend (`client/`) to a **Python FastAPI** Aggregation Gateway & Lifecycle Orchestrator (`server/`). It is optimized for consumer GPUs (e.g., 4GB NVIDIA RTX 3050 Laptop) using a **Mutual-Exclusion Zero-Waste VRAM Manager** that ensures only one engine and model occupies GPU memory at any given time.

### Supported Providers (5 Total)
1. **Ollama**: Dockerized on port `11434` with on-demand `keep_alive: 0` eviction.
2. **llama.cpp**: Dockerized `llama-server` with CUDA on port `8080`.
3. **KoboldCpp**: Dockerized `koboldcpp` with CUDA on port `5001`.
4. **LM Studio**: Host-bridged via `host.docker.internal:1234` + REST v0 control.
5. **Jan**: Host-bridged via `host.docker.internal:1337` local server.

---

## ⚡ Quick Start (Fresh Machine with Docker + GPU)

### 1. Clone & Start the Stack

```bash
git clone https://github.com/OMCHOKSI108/kultura.git
cd kultura
cp .env.example .env
docker compose up -d
```

Open **`http://localhost:3000`** in your browser.

### 2. Retrieve Initial Admin Password

If `ADMIN_PASS` is not set in `.env`, Kultura automatically generates a cryptographically secure random password and prints it once to startup logs:

```bash
docker compose logs gateway | grep "Generated random Admin password" -A 2
```

### 3. Change or Reset Admin Password via Terminal CLI

You can set or change the admin password at any time directly via the CLI:

```bash
# Inside running container:
docker compose exec gateway python scripts/admin_cli.py set-password \
  --email admin@example.com \
  --password "YourNewSecurePassword123!"

# Or on local development host:
python server/scripts/admin_cli.py set-password \
  --email admin@example.com \
  --password "YourNewSecurePassword123!"
```

### 4. Create User Accounts

- **Via Web UI**: Log in as Admin, click **Users** in the sidebar navigation, and click **Create User** (specify username, email, initial password, and role).
- **Via Terminal CLI**:
  ```bash
  docker compose exec gateway python scripts/admin_cli.py create-admin \
    --username newadmin \
    --email newadmin@example.com \
    --password "StrongAdminPass123!"
  ```

---

## 🔐 Baseline Security & Hardening

- **Production Mode Password Refusal**: In `ENVIRONMENT=production`, the gateway **refuses to start** if configured with default or weak passwords (e.g., `ucantrustme`, `admin`, or < 12 characters).
- **Offline Air-Gapped Mode (`KULTURA_OFFLINE=true`)**: Completely blocks outbound internet calls (web search, external Hugging Face queries). All models must be volume-mounted to `/models`.
- **Restricted Docker Socket Proxy**: The gateway does **not** mount `/var/run/docker.sock` directly. It communicates through `docker-socket-proxy`, granting only unprivileged container lifecycle controls (start/stop/inspect) on labelled containers without host access. See [Docker Socket Security Docs](docs/security_docker_socket.md).
- **Non-Root Containers**: Gateway runs as unprivileged user `kultura:10001` and frontend runs as `nextjs:1001`.
- **Liveness & Readiness Probes**: Built-in `/healthz` and `/readyz` endpoints for Kubernetes/Docker health checks.
- **Strict Private RBAC**: Cookie-based HttpOnly JWT sessions with double-submit CSRF protection (`X-CSRF-Token`). Standard users can load local models for inference and generate API keys, while model downloads and system observability remain strictly Admin-only.

---

## 🌟 Key Features

- **Single-Gateway Mutual Exclusion**: Unloads preceding models and stops conflicting GPU containers before launching the target model to prevent OOM errors.
- **Deep Reasoning & Thinking Tokens**: Normalizes raw output from all 5 engines, streaming `<think>...</think>` and `reasoning_content` tags into distinct, collapsible thinking blocks with duration and token counts.
- **System Observability & Analytics (Admin)**: Tracks P50, P95, and P99 latencies, TTFT, tokens/sec throughput, prompt/completion/thinking token accounting, per-user usage, and estimated USD compute costs.
- **Hugging Face Model Hub**: Search, filter (Tasks, Architectures, Quantizations), and download public or personal Hugging Face models (e.g. `OMCHOKSI108/mycustomModel`) with real-time SSE progress indicators.
- **OpenAI-Compatible Coding Agent API**: Generate self-service API keys (`kult_...`) to connect coding agents like Cursor, Continue, Aider, Claude Code, and Cline to `http://localhost:8000/v1/chat/completions`.
- **Multimodal Vision**: Encodes image attachments to OpenAI-compatible base64 `image_url` data URIs for vision-capable models.
- **Strict PostgreSQL 16 Persistence**: Saves sessions, messages, reasoning traces, attachments, metrics, and API keys across restarts.
- **Idle Auto-Unload TTL**: Background worker frees VRAM after 10 minutes of inactivity.

---

## 🐳 Official Docker Hub Images

All Kultura containers are first-party, non-root production images published on Docker Hub:

| Service | Docker Hub Repository | Profile | Description |
| :--- | :--- | :---: | :--- |
| **All-in-One Standalone** | [hub.docker.com/r/omchoksi/kultura](https://hub.docker.com/r/omchoksi/kultura) | Standalone | Single-container UI + Gateway + Embedded Postgres + Ollama |
| **Gateway & Joule Meter** | [hub.docker.com/r/omchoksi/kultura-gateway](https://hub.docker.com/r/omchoksi/kultura-gateway) | `core` | FastAPI orchestrator, 10 Hz NVML Joule meter, RBAC & VRAM manager |
| **Next.js 16 Web UI** | [hub.docker.com/r/omchoksi/kultura-frontend](https://hub.docker.com/r/omchoksi/kultura-frontend) | `core` | Chat workspace, reasoning traces, energy ledger & RAG/Voice UI |
| **Whisper STT** | [hub.docker.com/r/omchoksi/kultura-whisper](https://hub.docker.com/r/omchoksi/kultura-whisper) | `voice` | OpenAI-compatible Speech-to-Text (`faster-whisper`) |
| **Kokoro TTS** | [hub.docker.com/r/omchoksi/kultura-kokoro](https://hub.docker.com/r/omchoksi/kultura-kokoro) | `voice` | OpenAI-compatible Text-to-Speech (`espeak-ng` + `ffmpeg`) |
| **ONNX Embeddings** | [hub.docker.com/r/omchoksi/kultura-embeddings](https://hub.docker.com/r/omchoksi/kultura-embeddings) | `rag` | OpenAI-compatible `/v1/embeddings` (`BAAI/bge-small-en-v1.5`) |
| **Docling Parser** | [hub.docker.com/r/omchoksi/kultura-docling](https://hub.docker.com/r/omchoksi/kultura-docling) | `rag` | PDF, DOCX, XLSX & HTML to Markdown document parser |
| **MCP Tool Gateway** | [hub.docker.com/r/omchoksi/kultura-mcp](https://hub.docker.com/r/omchoksi/kultura-mcp) | `mcp` | Model Context Protocol JSON-RPC 2.0 tool server |

Start core + all optional capabilities with one command:
```bash
docker compose --profile all up -d
./stack-check.sh
```

---

## 🐳 Docker Compose Deployment

```yaml
version: '3.8'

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
      - ENVIRONMENT=production
      - ADMIN_ID=admin@example.com
      - ADMIN_PASS=  # Leave empty to generate secure password, or provide strong password
      - KULTURA_OFFLINE=false
    volumes:
      - ./models:/models
    depends_on:
      - db
      - docker-socket-proxy

  docker-socket-proxy:
    image: tecnativa/docker-socket-proxy:latest
    container_name: kultura-docker-proxy
    restart: unless-stopped
    environment:
      - CONTAINERS=1
      - POST=1
      - IMAGES=1
      - INFO=1
      - PING=1
      - EXEC=0
      - VOLUMES=0
      - SECRETS=0
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock:ro

  db:
    image: postgres:16-alpine
    container_name: kultura-db
    restart: unless-stopped
    environment:
      - POSTGRES_USER=kultura
      - POSTGRES_PASSWORD=kultura
      - POSTGRES_DB=kultura
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

---

## 📚 API Reference

Interactive OpenAPI / Swagger documentation is accessible at:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

- `GET /healthz`: Liveness probe.
- `GET /readyz`: Readiness probe (database connectivity and offline status).
- `GET /api/providers`: Provider statuses and container health.
- `GET /api/providers/vram`: Real-time NVIDIA VRAM telemetry.
- `GET /api/providers/{provider}/models`: Available models.
- `POST /api/providers/{provider}/load`: SSE stream of model loading progress.
- `POST /api/providers/unload`: Manual VRAM eject button.
- `POST /api/chat/completions`: Unified streaming chat endpoint with multimodal vision.
- `POST /v1/chat/completions`: OpenAI-compatible endpoint for developer agents.
- `GET/POST/PATCH/DELETE /api/sessions`: Chat history management.
- `GET /api/observability/overview`: P95 latency, throughput, token and cost telemetry.

---

## Showcase & Notebooks

Explore Kultura through interactive notebooks and live demos:

<p align="center">
  <a href="https://www.kaggle.com/code/omchoksi04/kultura"><img src="https://img.shields.io/badge/Kaggle-Kultura_Showcase-blue?logo=kaggle&logoColor=white" alt="Kaggle Notebook"></a>
  <a href="https://colab.research.google.com/"><img src="https://img.shields.io/badge/Colab-Open_in_Colab-orange?logo=googlecolab&logoColor=white" alt="Open in Colab"></a>
</p>

### Kaggle Showcase
**[Kultura AI Inference Showcase on Kaggle](https://www.kaggle.com/code/omchoksi04/kultura)**

A comprehensive Jupyter notebook demonstrating all Kultura features:
- Multi-provider inference (Ollama, llama.cpp, KoboldCpp)
- Zero-Waste VRAM management
- Real-time observability & metrics
- Multimodal vision capabilities
- Voice (STT/TTS) integration
- RAG & document processing
- Web search & grounded chat
- Economics & cost analysis
- API integration examples

Perfect for learning, testing, and showcasing Kultura's capabilities in an interactive environment.

### Try it Yourself
1. **On Kaggle**: Click the badge above to open the notebook directly
2. **On Colab**: Use the "Open in Colab" badge and update the `SERVER_URL`
3. **Locally**: Run the notebook with your local Kultura instance

---

## License

Distributed under the Apache 2.0 License.
