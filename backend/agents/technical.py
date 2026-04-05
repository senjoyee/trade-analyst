"""
Technical Analyst Agent — price action, momentum indicators, chart analysis.

Uses FMP MCP server for:
- Historical price data and charts
- Technical indicators (RSI, SMA, EMA, MACD, Bollinger Bands)
- Volume analysis and market performance
"""

from agents import Agent
from backend.config import MODEL_EXTRACTION, PROMPTS_DIR
from backend.models.agent_outputs import TechnicalAnalysis
from backend.tools.market_data import get_price_history
from backend.tools.technical_indicators import calculate_technical_indicators


def _load_prompt() -> str:
    return (PROMPTS_DIR / "technical.md").read_text(encoding="utf-8")


def create_technical_agent(mcp_servers=None):
    """Create a Technical Analyst agent, optionally with MCP servers."""
    fallback_tools = [get_price_history, calculate_technical_indicators]

    return Agent(
        name="Technical Analyst",
        instructions=_load_prompt(),
        model=MODEL_EXTRACTION,
        tools=fallback_tools if not mcp_servers else [],
        mcp_servers=mcp_servers or [],
        output_type=TechnicalAnalysis,
        handoff_description="Specialist for technical chart analysis, momentum indicators, and trend identification.",
    )


# Default instance
technical_agent = create_technical_agent()
