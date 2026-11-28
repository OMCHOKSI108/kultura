# ── Stage 1: Build Dependencies ──
FROM python:3.11.10-slim AS builder

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN python -m venv /opt/venv && \
    /opt/venv/bin/pip install --no-cache-dir --upgrade pip && \
    /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

# ── Stage 2: Hardened Production Runtime ──
FROM python:3.11.10-slim AS runner

LABEL org.opencontainers.image.title="Kultura AI Gateway" \
      org.opencontainers.image.description="Hardened Local Multi-Provider AI Inference Gateway with NVML Joule Meter, Zero-Waste VRAM Orchestration, and Strict RBAC" \
      org.opencontainers.image.url="https://github.com/OMCHOKSI108/kultura" \
      org.opencontainers.image.source="https://github.com/OMCHOKSI108/kultura" \
      org.opencontainers.image.documentation="https://github.com/OMCHOKSI108/kultura/blob/main/README.md" \
      org.opencontainers.image.version="0.2.0" \
      org.opencontainers.image.vendor="Kultura AI" \
      org.opencontainers.image.licenses="Apache-2.0" \
      org.opencontainers.image.authors="Om Choksi <omchoksi99@gmail.com>" \
      org.opencontainers.image.base.name="python:3.11.10-slim"

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    pciutils \
    && rm -rf /var/lib/apt/lists/*

# Copy virtualenv from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Create dedicated non-root user and group
RUN groupadd -r -g 10001 kultura && \
    useradd -r -u 10001 -g kultura -d /app -s /sbin/nologin kultura && \
    mkdir -p /models && \
    chown -R kultura:kultura /app /models /opt/venv

# Copy application source code
COPY --chown=kultura:kultura . .

# Strict security: run as unprivileged user
USER kultura

EXPOSE 8000

# Healthcheck probe against /healthz
HEALTHCHECK --interval=20s --timeout=5s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/healthz || exit 1

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
