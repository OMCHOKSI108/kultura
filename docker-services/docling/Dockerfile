FROM python:3.11.10-slim

LABEL org.opencontainers.image.title="Kultura Document Parser" \
      org.opencontainers.image.description="First-party PDF, DOCX, XLSX, and HTML to Markdown converter for Kultura RAG" \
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
    mkdir -p /var/lib/docling && \
    chown -R kultura:kultura /app /var/lib/docling

COPY --chown=kultura:kultura app.py .

USER kultura
EXPOSE 5001

HEALTHCHECK --interval=20s --timeout=5s --start-period=5s --retries=3 \
    CMD curl -sf http://localhost:5001/health || exit 1

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "5001"]
