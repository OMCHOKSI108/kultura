FROM python:3.11.10-slim

LABEL org.opencontainers.image.title="Kultura MCP Gateway" \
      org.opencontainers.image.description="First-party Model Context Protocol (MCP) tool gateway for Kultura AI" \
      org.opencontainers.image.url="https://github.com/OMCHOKSI108/kultura" \
      org.opencontainers.image.source="https://github.com/OMCHOKSI108/kultura" \
      org.opencontainers.image.version="0.2.0" \
      org.opencontainers.image.vendor="Kultura AI" \
      org.opencontainers.image.licenses="Apache-2.0"

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN groupadd -r -g 10001 kultura && \
    useradd -r -u 10001 -g kultura -d /app -s /sbin/nologin kultura && \
    mkdir -p /workspace /var/lib/mcp && \
    chown -R kultura:kultura /app /workspace /var/lib/mcp

COPY --chown=kultura:kultura app.py .

USER kultura
EXPOSE 3000

HEALTHCHECK --interval=20s --timeout=5s --start-period=5s --retries=3 \
    CMD curl -sf http://localhost:3000/health || exit 1

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "3000"]
