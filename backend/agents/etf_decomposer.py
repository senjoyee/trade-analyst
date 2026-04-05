"""
ETF Decomposition Agent — analyses ETF holdings, overlap, and cost.

Uses FMP MCP server for:
- ETF holdings and sector weightings
- Fund expense ratios and performance
- Overlap detection with individual stocks

Runs only for holdings classified as ETFs.
"""

from agents import Agent
from backend.config import MODEL_EXTRACTION, PROMPTS_DIR
from backend.models.agent_outputs import ETFAnalysis
from backend.tools.market_data import get_etf_holdings, get_company_profile


def _load_prompt() -> str:
    return (PROMPTS_DIR / "etf_decomposer.md").read_text(encoding="utf-8")


def create_etf_agent(mcp_servers=None):
    """Create an ETF Decomposition Analyst, optionally with MCP servers."""
    fallback_tools = [get_etf_holdings, get_company_profile]

    return Agent(
        name="ETF Decomposition Analyst",
        instructions=_load_prompt(),
        model=MODEL_EXTRACTION,
        tools=fallback_tools if not mcp_servers else [],
        mcp_servers=mcp_servers or [],
        output_type=ETFAnalysis,
        handoff_description="Specialist for ETF holdings decomposition, overlap analysis, and fund evaluation.",
    )


# Default instance
etf_decomposer_agent = create_etf_agent()
