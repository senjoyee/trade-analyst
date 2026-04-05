"""
Technical Analyst Agent — price action, momentum indicators, chart analysis.
"""

from agents import Agent
from backend.config import MODEL_EXTRACTION, PROMPTS_DIR
from backend.models.agent_outputs import TechnicalAnalysis
from backend.tools.market_data import get_price_history
from backend.tools.technical_indicators import calculate_technical_indicators


def _load_prompt() -> str:
    return (PROMPTS_DIR / "technical.md").read_text(encoding="utf-8")


technical_agent = Agent(
    name="Technical Analyst",
    instructions=_load_prompt(),
    model=MODEL_EXTRACTION,
    tools=[get_price_history, calculate_technical_indicators],
    output_type=TechnicalAnalysis,
    handoff_description="Specialist for technical chart analysis, momentum indicators, and trend identification.",
)
