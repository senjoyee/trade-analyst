"""
ETF Decomposition Agent — analyses ETF holdings, overlap, and cost.
Runs only for holdings classified as ETFs.
"""

from agents import Agent
from backend.config import MODEL_EXTRACTION, PROMPTS_DIR
from backend.models.agent_outputs import ETFAnalysis
from backend.tools.market_data import get_etf_holdings, get_company_profile


def _load_prompt() -> str:
    return (PROMPTS_DIR / "etf_decomposer.md").read_text(encoding="utf-8")


etf_decomposer_agent = Agent(
    name="ETF Decomposition Analyst",
    instructions=_load_prompt(),
    model=MODEL_EXTRACTION,
    tools=[get_etf_holdings, get_company_profile],
    output_type=ETFAnalysis,
    handoff_description="Specialist for ETF holdings decomposition, overlap analysis, and fund evaluation.",
)
