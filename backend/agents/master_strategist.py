"""
Master Portfolio Strategist — the central orchestrating agent.

Uses the Agent-as-Tool pattern: the strategist calls specialist sub-agents
as tools, maintaining a single thread of control and transparent reasoning.

Uses GPT-5.4 (the powerful model) for this critical decision-making role.
"""

from agents import Agent
from backend.config import MODEL_STRATEGIST, MODEL_EXTRACTION, PROMPTS_DIR
from backend.models.agent_outputs import PortfolioRecommendation

# Import agent factory functions
from backend.agents.fundamental import create_fundamental_agent
from backend.agents.technical import create_technical_agent
from backend.agents.news_sentiment import create_news_sentiment_agent
from backend.agents.macro_geopolitical import create_macro_agent
from backend.agents.etf_decomposer import create_etf_agent
from backend.agents.risk_assessor import create_risk_agent


def _load_prompt() -> str:
    return (PROMPTS_DIR / "master_strategist.md").read_text(encoding="utf-8")


def create_master_strategist(mcp_servers=None):
    """
    Create the Master Portfolio Strategist with Agent-as-Tool sub-agents.

    The strategist uses GPT-5.4 and orchestrates 6 specialist sub-agents,
    each wrapped as a tool. Sub-agents use GPT-5.4-mini for cost efficiency.

    Args:
        mcp_servers: Optional list of MCP servers to pass to sub-agents.
    """
    # Create specialist sub-agents (with MCP when available)
    fundamental = create_fundamental_agent(mcp_servers=mcp_servers)
    technical = create_technical_agent(mcp_servers=mcp_servers)
    sentiment = create_news_sentiment_agent(mcp_servers=mcp_servers)
    macro = create_macro_agent(mcp_servers=mcp_servers)
    etf = create_etf_agent(mcp_servers=mcp_servers)
    risk = create_risk_agent(mcp_servers=mcp_servers)

    # Wrap sub-agents as tools for the strategist
    # The strategist invokes them by name and they return structured results
    sub_agent_tools = [
        fundamental.as_tool(
            tool_name="analyse_fundamentals",
            tool_description=(
                "Run fundamental analysis on a stock. Input should be: "
                "'Analyse {TICKER} ({NAME}). Current value: {VALUE}, P/L: {PL}%.' "
                "Returns valuation verdict, financial health, growth outlook, and confidence."
            ),
        ),
        technical.as_tool(
            tool_name="analyse_technicals",
            tool_description=(
                "Run technical analysis on a stock or ETF. Input should be: "
                "'Perform technical analysis on {TICKER}.' "
                "Returns trend, momentum, RSI, MACD, support/resistance, and confidence."
            ),
        ),
        sentiment.as_tool(
            tool_name="analyse_sentiment",
            tool_description=(
                "Analyse news and sentiment for a stock or ETF. Input should be: "
                "'Analyse recent news and sentiment for {TICKER} ({NAME}).' "
                "Returns overall sentiment, sentiment score, catalysts, and risk events."
            ),
        ),
        macro.as_tool(
            tool_name="analyse_macro",
            tool_description=(
                "Analyse current macroeconomic conditions and geopolitical risks. "
                "Run ONCE per portfolio, not per-holding. Input: "
                "'Provide analysis of current macro conditions affecting global equity markets.' "
                "Returns market regime, interest rate outlook, geopolitical risks, sector rotation."
            ),
        ),
        etf.as_tool(
            tool_name="analyse_etf",
            tool_description=(
                "Decompose an ETF and analyse its holdings, overlap, and cost. "
                "Only for ETF holdings, not individual stocks. Input should be: "
                "'Analyse ETF {TICKER} ({NAME}). Portfolio also holds: {OTHER_STOCKS}.' "
                "Returns category, expense ratio, top holdings, and portfolio overlap."
            ),
        ),
        risk.as_tool(
            tool_name="assess_risk",
            tool_description=(
                "Assess portfolio-level risk metrics. Run ONCE after all individual analyses. "
                "Input should include all tickers and their weights: "
                "'Assess risk for portfolio: {TICKER}:{WEIGHT}, ... Total value: {VALUE}.' "
                "Returns beta, Sharpe ratio, VaR, concentration risk, and diversification score."
            ),
        ),
    ]

    return Agent(
        name="Master Portfolio Strategist",
        instructions=_load_prompt(),
        model=MODEL_STRATEGIST,  # GPT-5.4 — the heavy hitter
        tools=sub_agent_tools,
        output_type=PortfolioRecommendation,
        tool_use_behavior="run_llm_again",  # After each tool result, let the agent reason
    )


# Default instance (without MCP, for testing)
master_strategist_agent = create_master_strategist()
