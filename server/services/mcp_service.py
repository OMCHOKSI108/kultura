"""
MCP (Model Context Protocol) Tool Gateway Service
Integrates UplinkCrate (mcp-gateway) with Kultura RBAC and KULTURA_OFFLINE enforcement.
"""

import logging
from typing import Any, Optional
import httpx

from config import settings

logger = logging.getLogger("kultura.mcp")

OUTBOUND_TOOL_KEYWORDS = ("fetch", "http", "web", "search", "crawl", "scrape", "github", "brave", "tavily")


async def _resolve_mcp_endpoint() -> Optional[str]:
    async with httpx.AsyncClient(timeout=2.0) as client:
        for base in (settings.MCP_BASE_URL, settings.LOCAL_MCP_URL):
            try:
                res = await client.get(f"{base.rstrip('/')}/health")
                if res.status_code < 500:
                    return base.rstrip("/")
            except Exception:
                continue
    return None


class McpService:
    """Connects to the MCP Gateway sidecar to discover and execute MCP tools."""

    async def get_status(self) -> dict:
        endpoint = await _resolve_mcp_endpoint()
        return {
            "provider": "mcp-gateway",
            "available": endpoint is not None,
            "endpoint": endpoint,
            "offline_mode": settings.KULTURA_OFFLINE,
        }

    async def list_tools(self) -> list[dict]:
        endpoint = await _resolve_mcp_endpoint()
        if not endpoint:
            return []

        async with httpx.AsyncClient(timeout=10.0) as client:
            for path in ("/tools", "/api/tools", "/mcp/tools"):
                try:
                    res = await client.get(f"{endpoint}{path}")
                    if res.status_code == 200:
                        data = res.json()
                        tools = data if isinstance(data, list) else data.get("tools", [])
                        if settings.KULTURA_OFFLINE:
                            tools = [
                                t for t in tools
                                if not any(kw in str(t.get("name", "")).lower() for kw in OUTBOUND_TOOL_KEYWORDS)
                            ]
                        return tools
                except Exception:
                    continue
        return []

    async def execute_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict:
        if settings.KULTURA_OFFLINE and any(kw in tool_name.lower() for kw in OUTBOUND_TOOL_KEYWORDS):
            raise PermissionError(
                f"Tool '{tool_name}' is blocked because KULTURA_OFFLINE=true (air-gapped mode)."
            )

        endpoint = await _resolve_mcp_endpoint()
        if not endpoint:
            raise RuntimeError(
                "MCP Gateway is not running. Start it with: docker compose --profile mcp up -d"
            )

        async with httpx.AsyncClient(timeout=60.0) as client:
            payload = {"name": tool_name, "arguments": arguments}
            res = await client.post(f"{endpoint}/mcp", json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": payload,
            })
            res.raise_for_status()
            return res.json()


mcp_service = McpService()
