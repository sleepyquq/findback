# FindBack
# Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan
# Package C (owner: Zhou Renhao): LangChain / LangGraph implementation (Group 2).

"""Access to the five FindBack tools for the LangGraph workflow.

mcp_tools()   connects to the shared MCP server (python -m mcp_server.server)
              over stdio with langchain-mcp-adapters [4]. This is what the
              evaluation uses.
local_tools() calls mcp_server.search_tools / claim_tools directly in this
              process. Only for debugging the graph (FINDBACK_TOOLS=local).

Both give a ToolClient, which records every call in the trace
(contracts/run_output.md) and counts the calls for num_tool_calls.
"""

import json
import os
import sys
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Awaitable, Callable

from eval.tracing import Trace

# ---------------------------------------------------------------------------
# Section: Tool client

ROOT = Path(__file__).resolve().parent.parent

CallFn = Callable[[str, dict], Awaitable[dict]]


class ToolClient:
    def __init__(self, call: CallFn, trace: Trace):
        self._call = call
        self.trace = trace
        self.num_calls = 0

    async def call(self, name: str, **args) -> dict:
        """Call one tool. Arguments that are None are left out."""
        args = {k: v for k, v in args.items() if v is not None}
        self.trace.tool_call(name, args)
        self.num_calls += 1
        result = await self._call(name, args)
        self.trace.tool_result(name, result)
        return result


def _message_to_dict(message) -> dict:
    """Turn the ToolMessage from an MCP tool into the tool's JSON object."""
    artifact = getattr(message, "artifact", None)
    structured = getattr(artifact, "structured_content", None) if artifact else None
    if isinstance(structured, dict):
        return structured
    content = message.content
    if isinstance(content, list):  # list of content blocks
        content = "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in content)
    try:
        parsed = json.loads(content)
        return parsed if isinstance(parsed, dict) else {"result": parsed}
    except (TypeError, json.JSONDecodeError):
        return {"error": str(content)}


# ---------------------------------------------------------------------------
# Section: Tool back ends

@asynccontextmanager
async def mcp_tools(trace: Trace):
    """Start the MCP server as a subprocess and yield a ToolClient for it."""
    from langchain_mcp_adapters.client import MultiServerMCPClient
    from langchain_mcp_adapters.tools import load_mcp_tools

    client = MultiServerMCPClient({"findback": {
        "transport": "stdio",
        "command": sys.executable,
        "args": ["-m", "mcp_server.server"],
        "cwd": str(ROOT),
        "env": {"PYTHONIOENCODING": "utf-8"},
    }})
    async with client.session("findback") as session:
        tools = {t.name: t for t in await load_mcp_tools(session)}

        async def call(name: str, args: dict) -> dict:
            # Invoking with a ToolCall returns a ToolMessage that keeps the
            # structured result as its artifact.
            message = await tools[name].ainvoke(
                {"type": "tool_call", "id": uuid.uuid4().hex, "name": name, "args": args})
            return _message_to_dict(message)

        yield ToolClient(call, trace)


@asynccontextmanager
async def local_tools(trace: Trace):
    """Call the tool functions in-process (no MCP). Debugging only."""
    from mcp_server import claim_tools, search_tools

    functions = {
        "search_items": search_tools.search_items,
        "get_rules": search_tools.get_rules,
        "save_case": claim_tools.save_case,
        "load_case": claim_tools.load_case,
        "submit_claim": claim_tools.submit_claim,
    }

    async def call(name: str, args: dict) -> dict:
        return functions[name](**args)

    yield ToolClient(call, trace)


def open_tools(trace: Trace):
    """MCP tools unless FINDBACK_TOOLS=local."""
    if os.getenv("FINDBACK_TOOLS", "mcp").lower() == "local":
        return local_tools(trace)
    return mcp_tools(trace)

# ---------------------------------------------------------------------------
# References
# Numbers [1]-[4] follow README.md; [5]+ are added by package C.
# [1] Model Context Protocol, Python SDK. https://github.com/modelcontextprotocol/python-sdk
# [4] LangChain MCP adapters. https://github.com/langchain-ai/langchain-mcp-adapters
