<h1 align="center">Kultura</h1>

<p align="center">All-in-One Local Multi-Provider AI Inference Gateway & Web UI with Zero-Waste VRAM Management and Full Observability.</p>

<p align="center">
  <a href="https://hub.docker.com/r/omchoksi/kultura"><img src="https://img.shields.io/docker/pulls/omchoksi/kultura?color=blue&logo=docker" alt="Docker Pulls"></a>
  <a href="https://hub.docker.com/r/omchoksi/kultura"><img src="https://img.shields.io/docker/image-size/omchoksi/kultura/latest" alt="Image Size"></a>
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

## ⚡ Quick Start

Run the entire platform in a single command with Docker:

```bash
docker run -d \
  --name kultura \
  --gpus all \
  -p 3000:3000 \
  -p 8000:8000 \
  -p 11434:11434 \
  -v kultura_data:/var/lib/postgresql/data \
  -v kultura_models:/root/.ollama \
  -e ADMIN_ID=omchoksi99@gmail.com \
  -e ADMIN_PASS=ucantrustme \
  omchoksi/kultura:latest
```

Open your browser at **`http://localhost:3000`** to log in and start chatting.

---

## 🌟 Key Features

- **Single-Gateway Mutual Exclusion**: Unloads preceding models and stops conflicting GPU containers before launching the target model to prevent OOM errors.
- **Deep Reasoning & Thinking Tokens**: Normalizes raw output from all 5 engines, streaming `<think>...</think>` and `reasoning_content` tags into distinct, collapsible thinking blocks with duration and token counts.
- **System Observability & Analytics (Admin)**: Tracks P50, P95, and P99 latencies, TTFT, tokens/sec throughput, prompt/completion/thinking token accounting, per-user usage, and estimated USD compute costs.
- **Hugging Face Model Hub**: Search, filter (Tasks, Architectures, Quantizations), and download public or personal Hugging Face models (e.g. `OMCHOKSI108/mycustomModel`) with real-time SSE progress indicators.
- **Enterprise RBAC & Security**: Strict private application mode, HttpOnly cookie sessions, double-submit CSRF protection (`X-CSRF-Token`), and granular role boundaries separating Admin and Standard Users.
- **OpenAI-Compatible Coding Agent API**: Generate self-service API keys (`kult_...`) to connect coding agents like Cursor, Continue, Aider, Claude Code, and Cline to `http://localhost:8000/v1/chat/completions`.
- **Multimodal Vision**: Encodes image attachments to OpenAI-compatible base64 `image_url` data URIs for vision-capable models.
- **Strict PostgreSQL 16 Persistence**: Saves sessions, messages, reasoning traces, attachments, metrics, and API keys across restarts.
- **Idle Auto-Unload TTL**: Background worker frees VRAM after 10 minutes of inactivity.

---

## 🐳 Docker Compose Deployment

```yaml
version: '3.8'

services:
  kultura:
    image: omchoksi/kultura:latest
    container_name: kultura
    restart: unless-stopped
    ports:
      - "3000:3000"    # Web UI
      - "8000:8000"    # Gateway API & Swagger Docs
      - "11434:11434"  # Ollama Engine
    environment:
      - ADMIN_ID=omchoksi99@gmail.com
      - ADMIN_PASS=ucantrustme
      - SECRET_KEY=replace_with_a_secure_random_key
    volumes:
      - kultura_db:/var/lib/postgresql/data
      - kultura_models:/root/.ollama
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: all
              capabilities: [gpu]

volumes:
  kultura_db:
  kultura_models:
```

---

## 📚 API Reference

Interactive OpenAPI / Swagger documentation is accessible at:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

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

## 📄 License

Distributed under the Apache 2.0 License.
