"""
News & Sentiment Agent — analyses news flow, sentiment, and catalysts.
Uses OpenAI's built-in WebSearchTool for real-time geopolitical/breaking news.
"""

from agents import Agent, WebSearchTool
from backend.config import MODEL_EXTRACTION, PROMPTS_DIR
from backend.models.agent_outputs import NewsSentimentAnalysis
from backend.tools.news_fetcher import get_stock_news, get_earnings_calendar


def _load_prompt() -> str:
    return (PROMPTS_DIR / "news_sentiment.md").read_text(encoding="utf-8")


news_sentiment_agent = Agent(
    name="News & Sentiment Analyst",
    instructions=_load_prompt(),
    model=MODEL_EXTRACTION,
    tools=[
        get_stock_news,
        get_earnings_calendar,
        WebSearchTool(),  # OpenAI built-in web search for breaking news
    ],
    output_type=NewsSentimentAnalysis,
    handoff_description="Specialist for financial news analysis, sentiment scoring, and catalyst identification.",
)
