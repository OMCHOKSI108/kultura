#!/usr/bin/env bash
#
# Kultura Stack Health & Capability Verification Script
# Auto-detects Docker or Podman and verifies all running Kultura services.
# Usage: ./stack-check.sh
#

set -euo pipefail

GATEWAY_URL=${KULTURA_GATEWAY_URL:-http://127.0.0.1:8000}
FRONTEND_URL=${KULTURA_FRONTEND_URL:-http://127.0.0.1:3000}

if [ -n "${CONTAINER_ENGINE:-}" ]; then
  ENGINE="$CONTAINER_ENGINE"
elif command -v docker >/dev/null 2>&1; then
  ENGINE="docker"
elif command -v podman >/dev/null 2>&1; then
  ENGINE="podman"
else
  echo "Error: neither 'docker' nor 'podman' was found in PATH." >&2
  exit 1
fi

if [ -t 1 ]; then
  GREEN='\033[0;32m'
  RED='\033[0;31m'
  YELLOW='\033[0;33m'
  CYAN='\033[0;36m'
  NC='\033[0m'
else
  GREEN='' RED='' YELLOW='' CYAN='' NC=''
fi

PASS=0
FAIL=0
WARN=0

pass() { echo -e "  ${GREEN}✓${NC} $1"; PASS=$((PASS + 1)); }
fail() { echo -e "  ${RED}✗${NC} $1"; FAIL=$((FAIL + 1)); }
warn() { echo -e "  ${YELLOW}!${NC} $1"; WARN=$((WARN + 1)); }
info() { echo -e "${CYAN}▶${NC} $1"; }

CONTAINERS=$("$ENGINE" ps --format '{{.Names}} {{.State}} {{.Status}}' 2>/dev/null || true)

container_running() {
  echo "$CONTAINERS" | grep -q "^$1 running"
}

echo "==================================================================="
echo "  Kultura AI Stack Diagnostics ($ENGINE)"
echo "==================================================================="

info "Checking Core Containers..."
for svc in kultura-db kultura-docker-proxy kultura-gateway kultura-frontend kultura-ollama; do
  if container_running "$svc"; then
    pass "$svc is running"
  else
    warn "$svc is not running (may be running locally on host or stopped)"
  fi
done

info "Checking Gateway Probes & Hardware Telemetry ($GATEWAY_URL)..."
if curl -sf --max-time 5 "$GATEWAY_URL/healthz" >/dev/null 2>&1; then
  pass "GET /healthz -> 200 OK"
else
  fail "GET /healthz failed at $GATEWAY_URL/healthz"
fi

if curl -sf --max-time 5 "$GATEWAY_URL/readyz" >/dev/null 2>&1; then
  pass "GET /readyz -> 200 OK (PostgreSQL & Gateway ready)"
else
  fail "GET /readyz failed at $GATEWAY_URL/readyz"
fi

METRICS_OUT=$(curl -sf --max-time 5 "$GATEWAY_URL/metrics" 2>/dev/null || true)
if echo "$METRICS_OUT" | grep -q "kultura_gpu_power_watts"; then
  if echo "$METRICS_OUT" | grep -q 'method="measured"'; then
    POWER=$(echo "$METRICS_OUT" | awk -F' ' '/^kultura_gpu_power_watts/{print $2}' | head -n1)
    pass "NVML Joule Meter active (method=\"measured\", draw=${POWER}W)"
  else
    pass "Joule Meter active (method=\"estimated\" — no hardware NVML sensor)"
  fi
else
  warn "GET /metrics did not return GPU power telemetry"
fi

info "Checking Next.js Frontend ($FRONTEND_URL)..."
if curl -sf --max-time 5 "$FRONTEND_URL/" >/dev/null 2>&1; then
  pass "Frontend reachable at $FRONTEND_URL"
else
  fail "Frontend unreachable at $FRONTEND_URL"
fi

info "Checking Optional Capability Sidecars (Voice / RAG / MCP / TLS)..."
OPTIONAL_FOUND=0
for opt in kultura-whisper kultura-kokoro kultura-embeddings kultura-docling kultura-mcp kultura-caddy; do
  if container_running "$opt"; then
    pass "Optional service $opt is running"
    OPTIONAL_FOUND=1
  fi
done
if [ "$OPTIONAL_FOUND" -eq 0 ]; then
  warn "No optional sidecars running (enable with: docker compose --profile voice|rag|mcp|all up -d)"
fi

echo "-------------------------------------------------------------------"
echo -e "Summary: ${GREEN}$PASS passed${NC}, ${YELLOW}$WARN warnings${NC}, ${RED}$FAIL failed${NC}"
echo "-------------------------------------------------------------------"

if [ "$FAIL" -gt 0 ]; then
  exit 1
fi
