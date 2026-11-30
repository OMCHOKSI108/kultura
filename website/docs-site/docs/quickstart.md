# Quick Start & Deployment

Kultura can be deployed either as a **multi-container Docker Compose stack** (recommended for production) or as a **single standalone container** for quick evaluation.

---

## Option 1: Docker Compose (Recommended)

```bash
curl -sSL https://raw.githubusercontent.com/OMCHOKSI108/kultura/main/docker-compose.yml -o docker-compose.yml
docker compose up -d
```

Open **`http://localhost:3000`** in your browser.

### Retrieving the Auto-Generated Admin Password

If `ADMIN_PASS` is unset in `.env`, Kultura generates a secure random password on first boot and prints it once to the gateway logs:

```bash
docker compose logs gateway | grep "Generated random Admin password" -A 2
```

### Enabling Optional Profiles (Voice, RAG, MCP)

Kultura uses Docker Compose profiles so core deployments stay fast and lightweight:

| Profile | Services Started | Command |
| :--- | :--- | :--- |
| **Core (Default)** | `frontend`, `gateway`, `db` (pgvector), `ollama`, `docker-socket-proxy` | `docker compose up -d` |
| **Voice** | Core + `whisper` (STT `:9000`) + `kokoro` (TTS `:8880`) | `docker compose --profile voice up -d` |
| **RAG** | Core + `embeddings` (HF TEI) + `docling` (PDF/DOCX parser) | `docker compose --profile rag up -d` |
| **MCP** | Core + `mcp` (Model Context Protocol tools gateway) | `docker compose --profile mcp up -d` |
| **Everything** | All engines + Voice + RAG + MCP | `docker compose --profile all up -d` |

---

## Option 2: Single-Command Standalone Container

```bash
docker run -d \
  --name kultura \
  --gpus all \
  -p 3000:3000 \
  -p 8000:8000 \
  -v kultura_models:/models \
  omchoksi/kultura:latest
```

---

## Verifying Your Deployment (`stack-check.sh`)

Run the included diagnostic CLI to verify container health, PostgreSQL readiness, NVML GPU power telemetry, and optional sidecars:

```bash
./stack-check.sh
```
