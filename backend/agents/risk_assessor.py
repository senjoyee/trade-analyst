"""
Risk Assessment Agent — portfolio-level quantitative risk analysis.
Runs ONCE after all individual analyses are complete.
"""

from agents import Agent
from backend.config import MODEL_EXTRACTION, PROMPTS_DIR
from backend.models.agent_outputs import RiskAssessment
from backend.tools.technical_indicators import (
    calculate_portfolio_correlation,
    calculate_portfolio_risk_metrics,
)


def _load_prompt() -> str:
    return (PROMPTS_DIR / "risk_assessor.md").read_text(encoding="utf-8")


risk_assessor_agent = Agent(
    name="Risk Assessment Analyst",
    instructions=_load_prompt(),
    model=MODEL_EXTRACTION,
    tools=[calculate_portfolio_correlation, calculate_portfolio_risk_metrics],
    output_type=RiskAssessment,
    handoff_description="Specialist for portfolio risk quantification, correlation analysis, and stress testing.",
)
