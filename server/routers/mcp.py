"""
MCP (Model Context Protocol) Tool Gateway Router
- /api/mcp/status: MCP Gateway sidecar status & offline mode indicator
- /api/mcp/tools: Discover available MCP tools (outbound tools filtered if KULTURA_OFFLINE=true)
- /api/mcp/execute: Execute an MCP tool call
"""

from typing import Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from models import UserModel
from services.auth import get_current_user
from services.mcp_service import mcp_service

router = APIRouter(prefix="/api/mcp", tags=["mcp"])


class McpExecuteRequest(BaseModel):
    tool_name: str = Field(..., min_length=1, max_length=256)
    arguments: dict[str, Any] = Field(default_factory=dict)


@router.get("/status")
async def get_mcp_status(current_user: UserModel = Depends(get_current_user)):
    """Check MCP Gateway connectivity and air-gap status."""
    return await mcp_service.get_status()


@router.get("/tools")
async def list_mcp_tools(current_user: UserModel = Depends(get_current_user)):
    """List available MCP tools."""
    tools = await mcp_service.list_tools()
    return {"tools": tools, "count": len(tools)}


@router.post("/execute")
async def execute_mcp_tool(
    req: McpExecuteRequest,
    current_user: UserModel = Depends(get_current_user),
):
    """Execute an MCP tool call via the MCP Gateway."""
    try:
        result = await mcp_service.execute_tool(req.tool_name, req.arguments)
        return {"tool_name": req.tool_name, "result": result}
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"MCP execution failed: {e}")
