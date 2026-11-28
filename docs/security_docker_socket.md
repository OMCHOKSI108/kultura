# Docker Socket Security & Trust Boundary

## Threat Model
Mounting `/var/run/docker.sock` directly into an application container gives that container effective **root access** to the host machine. If an adversary exploits an application vulnerability or compromises a dependency, raw socket access allows them to:
- Spawn arbitrary privileged containers mounting host directories (`/`, `/etc`, `/root`).
- Read host secrets, inject malicious processes, or alter host firewall configurations.

## Architecture & Trust Boundary

Kultura enforces a strict security boundary by decoupling the FastAPI lifecycle gateway from the raw Docker socket using a **Restricted Docker Socket Proxy** (`docker-socket-proxy`).

```
┌─────────────────────────────────┐
│     kultura-gateway             │
│  (Non-root user: kultura:10001) │
└───────────────┬─────────────────┘
                │ HTTP API requests (DOCKER_HOST=tcp://docker-socket-proxy:2375)
                ▼
┌─────────────────────────────────┐
│   kultura-docker-proxy          │
│ (tecnativa/docker-socket-proxy) │
│                                 │
│  ALLOWED:                       │
│  ✓ GET /containers/json         │
│  ✓ POST /containers/*/start     │
│  ✓ POST /containers/*/stop      │
│  ✓ GET /images/json             │
│  ✓ GET /info, /_ping            │
│                                 │
│  BLOCKED:                       │
│  ✗ POST /containers/create      │
│  ✗ POST /containers/*/exec      │
│  ✗ Volumes management           │
│  ✗ Host filesystem mounts       │
│  ✗ Swarm / Secrets / Auth       │
└───────────────┬─────────────────┘
                │ Read-Only mount (/var/run/docker.sock:ro)
                ▼
┌─────────────────────────────────┐
│          Host Docker            │
└─────────────────────────────────┘
```

## Configuration Flags

| Capability | Setting | Purpose |
| :--- | :--- | :--- |
| `CONTAINERS` | `1` | Inspect container status and state |
| `POST` | `1` | Send start/stop signals to registered engine containers |
| `IMAGES` | `1` | Check if an engine image (e.g. `kultura-ollama:local`) is present |
| `INFO` / `PING` | `1` | Healthcheck and daemon connectivity |
| `EXEC` | `0` (Disabled) | Blocks executing arbitrary code inside existing containers |
| `VOLUMES` | `0` (Disabled) | Blocks creating or altering host volumes |
| `BUILD` | `0` (Disabled) | Blocks running image builds from within gateway |
| `SECRETS` | `0` (Disabled) | Blocks accessing Docker secrets |
