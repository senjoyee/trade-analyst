"""
MCP Server Manager — handles FMP MCP server lifecycle for agents.

The FMP MCP Server exposes 253+ financial data tools via MCP protocol.
We connect via SSE (Streamable HTTP) to the hosted instance or a self-hosted one.
"""

import logging
from contextlib import asynccontextmanager
from typing import Optional

from agents.mcp import MCPServerStreamableHttp

from backend.config import FMP_MCP_URL, FMP_API_KEY

logger = logging.getLogger(__name__)

# Singleton MCP server instance (reused across agent runs)
_fmp_mcp_server: Optional[MCPServerStreamableHttp] = None


def create_fmp_mcp_server() -> MCPServerStreamableHttp:
    """
    Create an FMP MCP server connection.

    The server supports dynamic tool discovery — agents can enable/disable
    specific toolsets (search, company, statements, quotes, news, etc.)
    at runtime via meta-tools.
    """
    # For the hosted instance, the FMP API key is passed per-session
    url = f"{FMP_MCP_URL}?apikey={FMP_API_KEY}"

    logger.info(f"Creating FMP MCP server connection: {FMP_MCP_URL}")

    return MCPServerStreamableHttp(
        params={
            "url": url,
            "timeout": 30,
            "sse_read_timeout": 300,
            # Some servers may reject the best-effort initialized notification
            # while still supporting subsequent MCP requests.
            "ignore_initialized_notification_failure": True,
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
