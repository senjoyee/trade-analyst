"""
Master Portfolio Strategist — the senior agent that synthesises all analyses.
Uses GPT-5.4 (the powerful model) for this critical decision-making role.
"""

from agents import Agent
from backend.config import MODEL_STRATEGIST, PROMPTS_DIR
from backend.models.agent_outputs import PortfolioRecommendation


def _load_prompt() -> str:
    return (PROMPTS_DIR / "master_strategist.md").read_text(encoding="utf-8")


master_strategist_agent = Agent(
    name="Master Portfolio Strategist",
    instructions=_load_prompt(),
    model=MODEL_STRATEGIST,  # GPT-5.4 — the heavy hitter
    tools=[],  # No tools — works from the compiled analysis data
    output_type=PortfolioRecommendation,
    handoff_description="The Chief Investment Strategist who synthesises all analyses into final recommendations.",
)
