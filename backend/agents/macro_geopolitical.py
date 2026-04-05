"""
Macro & Geopolitical Agent — broad economic and political risk analysis.

Uses FMP MCP server for:
- Treasury rates, GDP, inflation data
- Sector performance and market indexes
- Economic indicators and commodities

Runs ONCE per portfolio analysis, not per-holding.
Also uses OpenAI's WebSearchTool for current geopolitical intelligence.
"""

from agents import Agent, WebSearchTool
from backend.config import MODEL_EXTRACTION, PROMPTS_DIR
from backend.models.agent_outputs import MacroGeopoliticalAnalysis
from backend.tools.market_data import get_sector_performance, get_economic_indicators
from backend.tools.news_fetcher import get_market_news


def _load_prompt() -> str:
    return (PROMPTS_DIR / "macro_geopolitical.md").read_text(encoding="utf-8")


def create_macro_agent(mcp_servers=None):
    """Create a Macro & Geopolitical Strategist, optionally with MCP servers."""
    fallback_tools = [get_sector_performance, get_economic_indicators, get_market_news]

    # Always include WebSearchTool for geopolitical conditions
    tools = (fallback_tools if not mcp_servers else []) + [WebSearchTool()]

    return Agent(
        name="Macro & Geopolitical Strategist",
        instructions=_load_prompt(),
        model=MODEL_EXTRACTION,
        tools=tools,
        mcp_servers=mcp_servers or [],
        output_type=MacroGeopoliticalAnalysis,
        handoff_description="Specialist for macroeconomic conditions, geopolitical risks, interest rates, and sector implications.",
    )


# Default instance
macro_geopolitical_agent = create_macro_agent()
