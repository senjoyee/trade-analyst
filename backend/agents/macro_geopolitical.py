"""
Macro & Geopolitical Agent — broad economic and political risk analysis.
Runs ONCE per portfolio analysis, not per-holding.
"""

from agents import Agent, WebSearchTool
from backend.config import MODEL_EXTRACTION, PROMPTS_DIR
from backend.models.agent_outputs import MacroGeopoliticalAnalysis
from backend.tools.market_data import get_sector_performance, get_economic_indicators
from backend.tools.news_fetcher import get_market_news


def _load_prompt() -> str:
    return (PROMPTS_DIR / "macro_geopolitical.md").read_text(encoding="utf-8")


macro_geopolitical_agent = Agent(
    name="Macro & Geopolitical Strategist",
    instructions=_load_prompt(),
    model=MODEL_EXTRACTION,
    tools=[
        get_sector_performance,
        get_economic_indicators,
        get_market_news,
        WebSearchTool(),  # Critical for current geopolitical conditions
    ],
    output_type=MacroGeopoliticalAnalysis,
    handoff_description="Specialist for macroeconomic conditions, geopolitical risks, interest rates, and sector implications.",
)
