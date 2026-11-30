# Security, RBAC & Production HTTPS

Kultura is designed for private organizational deployments with strict isolation boundaries.

---

## 1. Strict Private Mode & RBAC

- **Authentication Gate**: Unauthenticated requests to protected endpoints return `401 Unauthorized`.
- **HttpOnly Cookies + Double-Submit CSRF**: Browser sessions use `HttpOnly` JWT cookies paired with `X-CSRF-Token` validation on state-changing requests.
- **Role Boundaries**:
  - **Admin**: Full access (manage users, providers, Hugging Face downloads, system observability, tenant-wide ledger).
  - **Standard User**: Chat inference, load already-downloaded models, manage own sessions, private RAG documents, self-service `kult_...` API keys, and view own energy/cost ledger.

---

## 2. Production Hardening

- **Weak Password Refusal**: When `ENVIRONMENT=production`, the gateway refuses to start with default/weak passwords (`admin`, `ucantrustme`, `< 12 chars`). If `ADMIN_PASS` is unset, it generates a random secret printed once to `docker logs`.
- **Non-Root Containers**: `kultura-gateway` runs as `kultura:10001`; `kultura-frontend` runs as `nextjs:1001`.
- **Restricted Docker Socket Proxy**: The gateway never mounts `/var/run/docker.sock` directly; it communicates through `tecnativa/docker-socket-proxy` with `AUTH=0`, `SECRETS=0`, `EXEC=0`, and `BUILD=0`.
- **Air-Gapped Offline Mode (`KULTURA_OFFLINE=true`)**: Blocks all outbound web searches, Hugging Face model downloads, and outbound MCP tools.

---

## 3. Automatic HTTPS with Caddy (`docker-compose.proxy.yml`)

When exposing Kultura beyond `localhost`, enable automatic Let's Encrypt TLS using the Caddy overlay:

```bash
export DOMAIN=ai.yourcompany.com
export ACME_EMAIL=devops@yourcompany.com

docker compose -f docker-compose.yml -f docker-compose.proxy.yml up -d
```

The proxy overlay binds direct HTTP ports (`3000`, `8000`) exclusively to `127.0.0.1` and serves encrypted HTTPS over ports `80`/`443`.
