"""
Fundamental Analyst Agent — analyses financial health, valuation, and growth.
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


fundamental_agent = Agent(
    name="Fundamental Analyst",
    instructions=_load_prompt(),
    model=MODEL_EXTRACTION,
    tools=[get_company_profile, get_financial_statements, get_key_ratios, get_analyst_ratings],
    output_type=FundamentalAnalysis,
    handoff_description="Specialist for financial statement analysis, valuation ratios, and earnings assessment.",
)
