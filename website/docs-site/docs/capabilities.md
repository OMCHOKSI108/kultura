# AI Capabilities: Engines, Voice, RAG & MCP

![Kultura Chat Interface](assets/chatarea.png)

---

## 1. Multi-Provider LLM Orchestration (5 Engines)

Kultura routes `/api/chat` and OpenAI-compatible `/v1/chat/completions` requests across five local inference engines:

1. **Ollama** (Docker native, `:11434`)
2. **llama.cpp** (`llama-server` with CUDA, `:8080`)
3. **KoboldCpp** (CUDA GGUF runner, `:5001`)
4. **LM Studio** (Host-bridged via `host.docker.internal:1234`)
5. **Jan** (Host-bridged via `host.docker.internal:1337`)

Before loading any target model, Kultura's **Mutual-Exclusion VRAM Manager** automatically evicts idle models from competing providers so consumer GPUs (4 GB – 16 GB VRAM) never crash with Out-Of-Memory errors.

---

## 2. Voice Models: Whisper STT & Kokoro TTS

Enable with `docker compose --profile voice up -d`.

- **Speech-to-Text (STT)**: Click the **Microphone** icon in the chat composer to dictate prompts via Whisper (`POST /api/audio/transcribe` or OpenAI-compatible `POST /v1/audio/transcriptions`).
- **Text-to-Speech (TTS)**: Click the **Speaker** icon on any assistant response to hear it read aloud via Kokoro (`POST /api/audio/speech` or `POST /v1/audio/speech`).

---

## 3. Private RAG Knowledge Base (`pgvector` + Docling + TEI)

Enable full sidecars with `docker compose --profile rag up -d` (plain-text/Markdown/JSON/CSV ingestion and local BoW-128 fallback work out of the box even without sidecars).

- **Document Parsing**: Uses **Docling** for PDF and DOCX extraction, with native UTF-8 parsing for code, Markdown, CSV, and JSON.
- **Embeddings & Storage**: Generates vectors via Hugging Face **TEI** (`BAAI/bge-small-en-v1.5`) and persists chunks in PostgreSQL (`pgvector/pgvector:pg16`).
- **Strict Ownership**: Every document and chunk is scoped to `user_id`. Cross-user queries return zero foreign chunks and cross-user deletions are rejected with `403 Forbidden`.

---

## 4. MCP Tool Gateway

Enable with `docker compose --profile mcp up -d`.

- Discovers tools exposed by the internal **MCP Gateway** (`GET /api/mcp/tools`) and executes tool calls (`POST /api/mcp/execute`).
- Automatically blocks outbound tools (`web_fetch`, `search`, `github`, etc.) when `KULTURA_OFFLINE=true`.
