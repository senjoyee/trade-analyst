"""
MCP Server Manager — handles FMP MCP server lifecycle for agents.

The FMP MCP Server exposes 253+ financial data tools via MCP protocol.
We connect via SSE (Streamable HTTP) to the hosted instance or a self-hosted one.
"""

import logging
from contextlib import asynccontextmanager
from typing import Optional

from agents.mcp import MCPServerSse

from backend.config import FMP_MCP_URL, FMP_API_KEY

logger = logging.getLogger(__name__)

# Singleton MCP server instance (reused across agent runs)
_fmp_mcp_server: Optional[MCPServerSse] = None


def create_fmp_mcp_server() -> MCPServerSse:
    """
    Create an FMP MCP server connection.

    The server supports dynamic tool discovery — agents can enable/disable
    specific toolsets (search, company, statements, quotes, news, etc.)
    at runtime via meta-tools.
    """
    headers = {
        "Content-Type": "application/json",
    }

    # For the hosted instance, the FMP API key is passed per-session
    # via the config query parameter
    import base64
    import json

    session_config = {"FMP_ACCESS_TOKEN": FMP_API_KEY}
    config_b64 = base64.b64encode(json.dumps(session_config).encode()).decode()

    url = f"{FMP_MCP_URL}?config={config_b64}"

    logger.info(f"Creating FMP MCP server connection: {FMP_MCP_URL}")

    return MCPServerSse(
        params={
            "url": url,
            "headers": headers,
            "timeout": 30,
        }
    )


@asynccontextmanager
async def get_fmp_mcp():
    """
    Async context manager that yields a connected FMP MCP server.

    Usage:
        async with get_fmp_mcp() as fmp:
            agent = Agent(mcp_servers=[fmp], ...)
    """
    server = create_fmp_mcp_server()
    try:
        async with server:
            logger.info("FMP MCP server connected successfully")
            yield server
    except Exception as e:
        logger.error(f"FMP MCP server connection failed: {e}")
        raise
