"""
Fundamental Analyst Agent — analyses financial health, valuation, and growth.

Uses FMP MCP server for comprehensive financial data:
- Company profiles, executives, sector info
- Income statements, balance sheets, cash flow
- Financial ratios, key metrics, DCF valuation
- Analyst ratings and price targets
"""

from agents import Agent
from backend.config import MODEL_EXTRACTION, PROMPTS_DIR
from backend.models.agent_outputs import FundamentalAnalysis
from backend.tools.market_data import (
    get_company_profile,
    get_financial_statements,
    get_key_ratios,
    get_analyst_ratings,
)


def _load_prompt() -> str:
    return (PROMPTS_DIR / "fundamental.md").read_text(encoding="utf-8")


def create_fundamental_agent(mcp_servers=None):
    """Create a Fundamental Analyst agent, optionally with MCP servers."""
    # Fallback tools if MCP is not available
    fallback_tools = [get_company_profile, get_financial_statements, get_key_ratios, get_analyst_ratings]

    return Agent(
        name="Fundamental Analyst",
        instructions=_load_prompt(),
        model=MODEL_EXTRACTION,
        tools=fallback_tools if not mcp_servers else [],
        mcp_servers=mcp_servers or [],
        output_type=FundamentalAnalysis,
        handoff_description="Specialist for financial statement analysis, valuation ratios, and earnings assessment.",
    )


# Default instance (without MCP, for backward compatibility)
fundamental_agent = create_fundamental_agent()
