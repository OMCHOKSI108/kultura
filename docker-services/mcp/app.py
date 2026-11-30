"""
Kultura MCP Gateway (First-Party)
Provides OpenAI/MCP-compatible JSON-RPC 2.0 tool discovery & execution.
"""

import ast
import operator
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
from bs4 import BeautifulSoup
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Kultura MCP Gateway", version="0.2.0")

WORKSPACE_DIR = Path(os.getenv("MCP_WORKSPACE_DIR", "/workspace")).resolve()

_ALLOWED_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _safe_eval_math(expr: str) -> float:
    node = ast.parse(expr, mode="eval").body

    def _eval(n: ast.AST) -> float:
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return float(n.value)
        if isinstance(n, ast.BinOp) and type(n.op) in _ALLOWED_OPS:
            return _ALLOWED_OPS[type(n.op)](_eval(n.left), _eval(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _ALLOWED_OPS:
            return _ALLOWED_OPS[type(n.op)](_eval(n.operand))
        raise ValueError("Unsupported expression")

    return _eval(node)


TOOLS = [
    {
        "name": "get_current_time",
        "description": "Return the current UTC date and time in ISO-8601 format.",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "calculate",
        "description": "Safely evaluate an arithmetic math expression (e.g. '(12.5 * 4) / 2').",
        "inputSchema": {
            "type": "object",
            "properties": {"expression": {"type": "string"}},
            "required": ["expression"],
        },
    },
    {
        "name": "list_workspace_files",
        "description": "List files inside the mounted read-only /workspace directory.",
        "inputSchema": {
            "type": "object",
            "properties": {"subdir": {"type": "string", "default": ""}},
            "required": [],
        },
    },
    {
        "name": "read_workspace_file",
        "description": "Read a text file from the mounted /workspace directory (max 32 KB).",
        "inputSchema": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
        },
    },
    {
        "name": "web_fetch",
        "description": "Fetch and extract clean text from a public HTTP/HTTPS URL.",
        "inputSchema": {
            "type": "object",
            "properties": {"url": {"type": "string"}},
            "required": ["url"],
        },
    },
]


class RpcRequest(BaseModel):
    jsonrpc: str = "2.0"
    id: int | str | None = 1
    method: str
    params: dict[str, Any] = {}


@app.get("/health")
def health():
    return {"status": "ok", "service": "kultura-mcp", "tools_count": len(TOOLS)}


@app.get("/tools")
def list_tools():
    return {"tools": TOOLS}


async def _run_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if name == "get_current_time":
        return {"utc": datetime.now(timezone.utc).isoformat()}

    if name == "calculate":
        expr = str(arguments.get("expression", ""))
        if not expr:
            raise ValueError("Missing 'expression'")
        return {"expression": expr, "result": _safe_eval_math(expr)}

    if name == "list_workspace_files":
        subdir = str(arguments.get("subdir", "")).lstrip("/")
        target = (WORKSPACE_DIR / subdir).resolve()
        if not str(target).startswith(str(WORKSPACE_DIR)):
            raise PermissionError("Path traversal outside workspace is forbidden")
        if not target.exists():
            return {"files": [], "note": "Workspace directory not mounted or empty"}
        items = [p.name + ("/" if p.is_dir() else "") for p in sorted(target.iterdir())[:200]]
        return {"directory": str(subdir or "."), "files": items}

    if name == "read_workspace_file":
        rel = str(arguments.get("path", "")).lstrip("/")
        target = (WORKSPACE_DIR / rel).resolve()
        if not str(target).startswith(str(WORKSPACE_DIR)):
            raise PermissionError("Path traversal outside workspace is forbidden")
        if not target.is_file():
            raise FileNotFoundError(f"File not found: {rel}")
        text = target.read_text(encoding="utf-8", errors="replace")[:32768]
        return {"path": rel, "content": text}

    if name == "web_fetch":
        url = str(arguments.get("url", ""))
        if not url.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            res = await client.get(url)
            res.raise_for_status()
            soup = BeautifulSoup(res.text, "html.parser")
            for tag in soup(["script", "style", "noscript"]):
                tag.decompose()
            clean_text = " ".join(soup.get_text(separator=" ").split())[:16000]
            return {"url": url, "status": res.status_code, "text": clean_text}

    raise KeyError(f"Unknown tool: {name}")


@app.post("/mcp")
async def mcp_rpc(req: RpcRequest):
    if req.method == "tools/list":
        return {"jsonrpc": "2.0", "id": req.id, "result": {"tools": TOOLS}}

    if req.method == "tools/call":
        name = req.params.get("name", "")
        arguments = req.params.get("arguments", {}) or {}
        try:
            output = await _run_tool(name, arguments)
            return {"jsonrpc": "2.0", "id": req.id, "result": {"content": output}}
        except KeyError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except PermissionError as e:
            raise HTTPException(status_code=403, detail=str(e))
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))

    raise HTTPException(status_code=400, detail=f"Unsupported RPC method: {req.method}")
