"""
News fetching tools for the News & Sentiment agent.
Uses FMP's news API and the OpenAI built-in web_search tool for broader coverage.
"""

import logging
import aiohttp
from agents import function_tool
from backend.config import FMP_API_KEY, FMP_BASE_URL, CACHE_TTL_NEWS
from backend.tools.cache import cache_get, cache_set

logger = logging.getLogger(__name__)


@function_tool
async def get_stock_news(ticker: str, limit: int = 10) -> str:
    """
    Get recent financial news articles for a specific stock or ETF.
    Returns headlines, dates, summaries, and source URLs.
    """
    cached = await cache_get("news", f"{ticker}_{limit}")
    if cached:
        return str(cached)

    if not FMP_API_KEY:
        return f"FMP_API_KEY not configured — cannot fetch news for {ticker}"

    url = f"{FMP_BASE_URL}/stock_news"
    params = {"tickers": ticker, "limit": limit, "apikey": FMP_API_KEY}

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    articles = [
                        {
                            "title": a.get("title", ""),
                            "date": a.get("publishedDate", ""),
                            "text": a.get("text", "")[:300],
                            "source": a.get("site", ""),
                            "url": a.get("url", ""),
                            "sentiment": a.get("sentiment", ""),
                        }
                        for a in data[:limit]
                    ]
                    result = {"ticker": ticker, "article_count": len(articles), "articles": articles}
                    await cache_set("news", f"{ticker}_{limit}", result, CACHE_TTL_NEWS)
                    return str(result)
                else:
                    return f"FMP news API returned status {resp.status} for {ticker}"
    except Exception as e:
        logger.error(f"News fetch failed for {ticker}: {e}")
        return f"Error fetching news for {ticker}: {e}"


@function_tool
async def get_market_news(limit: int = 15) -> str:
    """Get general market news and financial headlines (not stock-specific)."""
    cached = await cache_get("news", "general_market")
    if cached:
        return str(cached)

    if not FMP_API_KEY:
        return "FMP_API_KEY not configured"

    url = f"{FMP_BASE_URL}/stock_news"
    params = {"limit": limit, "apikey": FMP_API_KEY}

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    articles = [
                        {
                            "title": a.get("title", ""),
                            "date": a.get("publishedDate", ""),
                            "text": a.get("text", "")[:300],
                            "source": a.get("site", ""),
                        }
                        for a in data[:limit]
                    ]
                    result = {"article_count": len(articles), "articles": articles}
                    await cache_set("news", "general_market", result, CACHE_TTL_NEWS)
                    return str(result)
                else:
                    return f"Market news API returned status {resp.status}"
    except Exception as e:
        return f"Error fetching market news: {e}"


@function_tool
async def get_earnings_calendar(ticker: str) -> str:
    """Get upcoming and recent earnings dates for a stock."""
    cached = await cache_get("earnings", ticker)
    if cached:
        return str(cached)

    if not FMP_API_KEY:
        return f"FMP_API_KEY not configured"

    url = f"{FMP_BASE_URL}/earning_calendar"
    params = {"symbol": ticker, "apikey": FMP_API_KEY}

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    earnings = [
                        {
                            "date": e.get("date"),
                            "eps_estimated": e.get("epsEstimated"),
                            "eps_actual": e.get("eps"),
                            "revenue_estimated": e.get("revenueEstimated"),
                            "revenue_actual": e.get("revenue"),
                        }
                        for e in data[:4]
                    ]
                    result = {"ticker": ticker, "earnings": earnings}
                    await cache_set("earnings", ticker, result, CACHE_TTL_NEWS)
                    return str(result)
                else:
                    return f"Earnings calendar API returned status {resp.status}"
    except Exception as e:
        return f"Error fetching earnings calendar for {ticker}: {e}"
