"""
Risk Assessment Agent — portfolio-level quantitative risk analysis.

Uses local tools for:
- Portfolio correlation matrix calculation
- Portfolio risk metrics (beta, Sharpe, VaR, drawdown)

Also uses FMP MCP server for supplementary market data when available.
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


def create_risk_agent(mcp_servers=None):
    """Create a Risk Assessment Analyst, optionally with MCP servers."""
    # Risk agent always keeps local tools (they do computation, not API calls)
    local_tools = [calculate_portfolio_correlation, calculate_portfolio_risk_metrics]

    return Agent(
        name="Risk Assessment Analyst",
        instructions=_load_prompt(),
        model=MODEL_EXTRACTION,
        tools=local_tools,
        mcp_servers=mcp_servers or [],
        output_type=RiskAssessment,
        handoff_description="Specialist for portfolio risk quantification, correlation analysis, and stress testing.",
    )


# Default instance
risk_assessor_agent = create_risk_agent()
