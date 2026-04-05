"""
News & Sentiment Agent — analyses news flow, sentiment, and catalysts.

Uses FMP MCP server for:
- Stock/company financial news
- Press releases
- Earnings calendar and earnings surprises

Also uses OpenAI's WebSearchTool for real-time breaking news.
"""

from agents import Agent, WebSearchTool
from backend.config import MODEL_EXTRACTION, PROMPTS_DIR
from backend.models.agent_outputs import NewsSentimentAnalysis
from backend.tools.news_fetcher import get_stock_news, get_earnings_calendar


def _load_prompt() -> str:
    return (PROMPTS_DIR / "news_sentiment.md").read_text(encoding="utf-8")


def create_news_sentiment_agent(mcp_servers=None):
    """Create a News & Sentiment Analyst, optionally with MCP servers."""
    fallback_tools = [get_stock_news, get_earnings_calendar]

    # Always include WebSearchTool for breaking news
    tools = (fallback_tools if not mcp_servers else []) + [WebSearchTool()]

    return Agent(
        name="News & Sentiment Analyst",
        instructions=_load_prompt(),
        model=MODEL_EXTRACTION,
        tools=tools,
        mcp_servers=mcp_servers or [],
        output_type=NewsSentimentAnalysis,
        handoff_description="Specialist for financial news analysis, sentiment scoring, and catalyst identification.",
    )


# Default instance
news_sentiment_agent = create_news_sentiment_agent()
