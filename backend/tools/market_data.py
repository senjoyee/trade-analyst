"""
Market data tools: FMP (primary) + yfinance (fallback).
Exposed as @function_tool for the OpenAI Agents SDK.
"""

import logging
import aiohttp
import yfinance as yf
from datetime import datetime, timedelta
from agents import function_tool
from backend.config import FMP_API_KEY, FMP_BASE_URL, CACHE_TTL_PRICE, CACHE_TTL_FUNDAMENTALS
from backend.tools.cache import cache_get, cache_set

logger = logging.getLogger(__name__)

_TICKER_ALIASES = {
    "IUSN.L": ["IUSN.L", "IUSN", "IUSN-GB"],
    "SWDA.L": ["SWDA.L", "SWDA", "IWDA.L"],
    "EIMI.L": ["EIMI.L", "EIMI"],
    "AGGG.L": ["AGGG.L", "AGGG"],
    "IWDP.L": ["IWDP.L", "IWDP"],
}


def _ticker_candidates(ticker: str) -> list[str]:
    """Return candidate ticker symbols for fallbacks across providers."""
    normalized = (ticker or "").strip().upper()
    if not normalized:
        return []

    candidates: list[str] = []
    for candidate in [normalized, normalized.replace(".", "-"), normalized.replace("-", ".")]:
        if candidate and candidate not in candidates:
            candidates.append(candidate)

    for alias in _TICKER_ALIASES.get(normalized, []):
        if alias not in candidates:
            candidates.append(alias)

    return candidates


def _period_to_from_date(period: str) -> str:
    """Map yfinance-like period strings to an ISO start date for FMP endpoints."""
    now = datetime.utcnow()
    mapping_days = {
        "1mo": 31,
        "3mo": 93,
        "6mo": 186,
        "1y": 366,
        "2y": 731,
        "5y": 1827,
    }
    days = mapping_days.get(period, 186)
    return (now - timedelta(days=days)).date().isoformat()


# ═══════════════════════════════════════════════════════════
#  FMP API helpers
# ═══════════════════════════════════════════════════════════

async def _fmp_get(endpoint: str, params: dict | None = None) -> dict | list | None:
    """Make an async GET request to the FMP API."""
    if not FMP_API_KEY:
        logger.warning("FMP_API_KEY not set, skipping FMP request")
        return None

    url = f"{FMP_BASE_URL}/{endpoint}"
    all_params = {"apikey": FMP_API_KEY}
    if params:
        all_params.update(params)

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=all_params, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                if resp.status == 200:
                    return await resp.json()
                else:
                    if resp.status in (401, 403, 429):
                        logger.info(f"FMP API status {resp.status} for {endpoint}")
                    else:
                        logger.warning(f"FMP API error {resp.status} for {endpoint}")
                    return None
    except Exception as e:
        logger.error(f"FMP request failed: {e}")
        return None


# ═══════════════════════════════════════════════════════════
#  Function Tools (exposed to agents)
# ═══════════════════════════════════════════════════════════

@function_tool
async def get_company_profile(ticker: str) -> str:
    """Get company profile including sector, market cap, description, and whether it's an ETF."""
    # Check cache
    cached = await cache_get("profile", ticker)
    if cached:
        return str(cached)

    # Try FMP first
    data = await _fmp_get(f"profile/{ticker}")
    if data and len(data) > 0:
        profile = data[0]
        result = {
            "ticker": ticker,
            "name": profile.get("companyName", ""),
            "sector": profile.get("sector", ""),
            "industry": profile.get("industry", ""),
            "market_cap": profile.get("mktCap", 0),
            "price": profile.get("price", 0),
            "description": profile.get("description", "")[:500],
            "is_etf": profile.get("isEtf", False),
            "exchange": profile.get("exchangeShortName", ""),
            "country": profile.get("country", ""),
        }
        await cache_set("profile", ticker, result, CACHE_TTL_FUNDAMENTALS)
        return str(result)

    # Fallback to yfinance
    try:
        stock = yf.Ticker(ticker)
        info = stock.info
        result = {
            "ticker": ticker,
            "name": info.get("longName", info.get("shortName", ticker)),
            "sector": info.get("sector", ""),
            "industry": info.get("industry", ""),
            "market_cap": info.get("marketCap", 0),
            "price": info.get("currentPrice", info.get("regularMarketPrice", 0)),
            "description": info.get("longBusinessSummary", "")[:500],
            "is_etf": info.get("quoteType", "").upper() == "ETF",
            "exchange": info.get("exchange", ""),
            "country": info.get("country", ""),
        }
        await cache_set("profile", ticker, result, CACHE_TTL_FUNDAMENTALS)
        return str(result)
    except Exception as e:
        logger.error(f"yfinance fallback failed for {ticker}: {e}")
        return f"Error: could not retrieve profile for {ticker}"


@function_tool
async def get_financial_statements(ticker: str) -> str:
    """Get income statement, balance sheet, and cash flow data for the last 4 years."""
    cached = await cache_get("financials", ticker)
    if cached:
        return str(cached)

    result = {}

    # Income statement
    income = await _fmp_get(f"income-statement/{ticker}", {"limit": "4"})
    if income:
        result["income_statement"] = [
            {
                "date": item.get("date"),
                "revenue": item.get("revenue"),
                "net_income": item.get("netIncome"),
                "gross_profit": item.get("grossProfit"),
                "operating_income": item.get("operatingIncome"),
                "eps": item.get("eps"),
            }
            for item in income[:4]
        ]

    # Balance sheet
    balance = await _fmp_get(f"balance-sheet-statement/{ticker}", {"limit": "4"})
    if balance:
        result["balance_sheet"] = [
            {
                "date": item.get("date"),
                "total_assets": item.get("totalAssets"),
                "total_liabilities": item.get("totalLiabilities"),
                "total_equity": item.get("totalStockholdersEquity"),
                "cash": item.get("cashAndCashEquivalents"),
                "total_debt": item.get("totalDebt"),
            }
            for item in balance[:4]
        ]

    # Cash flow
    cashflow = await _fmp_get(f"cash-flow-statement/{ticker}", {"limit": "4"})
    if cashflow:
        result["cash_flow"] = [
            {
                "date": item.get("date"),
                "operating_cashflow": item.get("operatingCashFlow"),
                "capex": item.get("capitalExpenditure"),
                "free_cashflow": item.get("freeCashFlow"),
                "dividends_paid": item.get("dividendsPaid"),
            }
            for item in cashflow[:4]
        ]

    if not result:
        # Fallback to yfinance
        try:
            stock = yf.Ticker(ticker)
            income_df = stock.income_stmt
            if income_df is not None and not income_df.empty:
                result["income_statement_summary"] = income_df.head(4).to_dict()
            balance_df = stock.balance_sheet
            if balance_df is not None and not balance_df.empty:
                result["balance_sheet_summary"] = balance_df.head(4).to_dict()
        except Exception as e:
            logger.error(f"yfinance financials fallback failed for {ticker}: {e}")

    await cache_set("financials", ticker, result, CACHE_TTL_FUNDAMENTALS)
    return str(result) if result else f"No financial data available for {ticker}"


@function_tool
async def get_key_ratios(ticker: str) -> str:
    """Get key financial ratios: P/E, P/B, ROE, debt/equity, FCF yield, dividend yield."""
    cached = await cache_get("ratios", ticker)
    if cached:
        return str(cached)

    data = await _fmp_get(f"ratios/{ticker}", {"limit": "1"})
    if data and len(data) > 0:
        ratios = data[0]
        result = {
            "ticker": ticker,
            "pe_ratio": ratios.get("priceEarningsRatio"),
            "pb_ratio": ratios.get("priceToBookRatio"),
            "ps_ratio": ratios.get("priceToSalesRatio"),
            "roe": ratios.get("returnOnEquity"),
            "roa": ratios.get("returnOnAssets"),
            "debt_to_equity": ratios.get("debtEquityRatio"),
            "current_ratio": ratios.get("currentRatio"),
            "dividend_yield": ratios.get("dividendYield"),
            "payout_ratio": ratios.get("payoutRatio"),
            "fcf_yield": ratios.get("freeCashFlowYield", ratios.get("priceToFreeCashFlowsRatio")),
            "gross_margin": ratios.get("grossProfitMargin"),
            "operating_margin": ratios.get("operatingProfitMargin"),
            "net_margin": ratios.get("netProfitMargin"),
        }
        await cache_set("ratios", ticker, result, CACHE_TTL_FUNDAMENTALS)
        return str(result)

    # Fallback
    try:
        stock = yf.Ticker(ticker)
        info = stock.info
        result = {
            "ticker": ticker,
            "pe_ratio": info.get("trailingPE"),
            "pb_ratio": info.get("priceToBook"),
            "roe": info.get("returnOnEquity"),
            "debt_to_equity": info.get("debtToEquity"),
            "dividend_yield": info.get("dividendYield"),
            "profit_margin": info.get("profitMargins"),
        }
        await cache_set("ratios", ticker, result, CACHE_TTL_FUNDAMENTALS)
        return str(result)
    except Exception as e:
        return f"Error getting ratios for {ticker}: {e}"


@function_tool
async def get_analyst_ratings(ticker: str) -> str:
    """Get analyst consensus: buy/hold/sell ratings and target prices."""
    cached = await cache_get("analyst", ticker)
    if cached:
        return str(cached)

    data = await _fmp_get(f"analyst-stock-recommendations/{ticker}")
    if data and len(data) > 0:
        recent = data[:5]
        result = {
            "ticker": ticker,
            "recommendations": [
                {
                    "date": r.get("date"),
                    "analyst": r.get("analystName", ""),
                    "company": r.get("analystCompany", ""),
                    "rating": r.get("newGrade", r.get("recommendationKey", "")),
                }
                for r in recent
            ],
        }
        # Also get consensus
        consensus = await _fmp_get(f"grade/{ticker}", {"limit": "1"})
        if consensus:
            result["consensus"] = consensus

        await cache_set("analyst", ticker, result, CACHE_TTL_FUNDAMENTALS)
        return str(result)

    # Fallback
    try:
        stock = yf.Ticker(ticker)
        recs = stock.recommendations
        if recs is not None and not recs.empty:
            result = {"ticker": ticker, "recommendations": recs.tail(5).to_dict("records")}
            await cache_set("analyst", ticker, result, CACHE_TTL_FUNDAMENTALS)
            return str(result)
    except Exception:
        pass

    return f"No analyst ratings available for {ticker}"


@function_tool
async def get_price_history(ticker: str, period: str = "6mo") -> str:
    """Get OHLCV price history. Period options: 1mo, 3mo, 6mo, 1y, 2y, 5y."""
    cached = await cache_get("price_history", f"{ticker}_{period}")
    if cached:
        return str(cached)

    # Try yfinance across candidate symbol forms first.
    for candidate in _ticker_candidates(ticker):
        try:
            stock = yf.Ticker(candidate)
            hist = stock.history(period=period)
            if hist is None or hist.empty:
                continue

            records = []
            for date, row in hist.iterrows():
                records.append({
                    "date": str(date.date()),
                    "open": round(row["Open"], 2),
                    "high": round(row["High"], 2),
                    "low": round(row["Low"], 2),
                    "close": round(row["Close"], 2),
                    "volume": int(row["Volume"]),
                })

            result = {
                "ticker": ticker,
                "resolved_symbol": candidate,
                "period": period,
                "data_points": len(records),
                "latest_price": records[-1]["close"] if records else 0,
                "prices": records[-60:],
            }
            await cache_set("price_history", f"{ticker}_{period}", result, CACHE_TTL_PRICE)
            return str(result)
        except Exception:
            continue

    # Fallback to FMP historical prices if yfinance has no usable ticker.
    from_date = _period_to_from_date(period)
    for candidate in _ticker_candidates(ticker):
        fmp_data = await _fmp_get(
            f"historical-price-full/{candidate}",
            {"from": from_date, "serietype": "line"},
        )
        historical = fmp_data.get("historical") if isinstance(fmp_data, dict) else None
        if not historical:
            continue

        records = []
        for row in reversed(historical):
            close = row.get("close")
            if close is None:
                continue
            records.append({
                "date": row.get("date"),
                "open": round(row.get("open", close), 2),
                "high": round(row.get("high", close), 2),
                "low": round(row.get("low", close), 2),
                "close": round(close, 2),
                "volume": int(row.get("volume", 0) or 0),
            })

        if not records:
            continue

        result = {
            "ticker": ticker,
            "resolved_symbol": candidate,
            "period": period,
            "data_points": len(records),
            "latest_price": records[-1]["close"],
            "prices": records[-60:],
        }
        await cache_set("price_history", f"{ticker}_{period}", result, CACHE_TTL_PRICE)
        return str(result)

    return f"No price history available for {ticker}"


@function_tool
async def get_etf_holdings(ticker: str) -> str:
    """Get top holdings and info for an ETF."""
    cached = await cache_get("etf_holdings", ticker)
    if cached:
        return str(cached)

    data = await _fmp_get(f"etf-holder/{ticker}")
    if data and len(data) > 0:
        result = {
            "ticker": ticker,
            "top_holdings": [
                {
                    "asset": h.get("asset", ""),
                    "name": h.get("name", ""),
                    "weight": h.get("weightPercentage", 0),
                    "shares": h.get("sharesNumber", 0),
                }
                for h in data[:15]
            ],
        }

        # Get ETF info
        info = await _fmp_get(f"etf-info/{ticker}")
        if info and len(info) > 0:
            etf_info = info[0]
            result["etf_info"] = {
                "name": etf_info.get("name", ""),
                "expense_ratio": etf_info.get("expenseRatio", 0),
                "aum": etf_info.get("aum", 0),
                "nav": etf_info.get("navPrice", 0),
                "holdings_count": etf_info.get("holdingsCount", 0),
            }

        await cache_set("etf_holdings", ticker, result, CACHE_TTL_FUNDAMENTALS)
        return str(result)

    return f"No ETF holdings data available for {ticker}"


@function_tool
async def get_sector_performance() -> str:
    """Get current sector performance data."""
    cached = await cache_get("sector", "performance")
    if cached:
        return str(cached)

    data = await _fmp_get("sector-performance")
    if data:
        await cache_set("sector", "performance", data, CACHE_TTL_PRICE)
        return str(data)

    return "Sector performance data unavailable"


@function_tool
async def get_economic_indicators() -> str:
    """Get key economic indicators: GDP growth, inflation, unemployment, interest rates."""
    cached = await cache_get("macro", "indicators")
    if cached:
        return str(cached)

    result = {}

    # Treasury yields as a proxy for interest rates
    treasury = await _fmp_get("treasury", {"from": "2024-01-01"})
    if treasury and len(treasury) > 0:
        latest = treasury[0]
        result["treasury_yields"] = {
            "date": latest.get("date"),
            "month_1": latest.get("month1"),
            "month_6": latest.get("month6"),
            "year_1": latest.get("year1"),
            "year_2": latest.get("year2"),
            "year_5": latest.get("year5"),
            "year_10": latest.get("year10"),
            "year_30": latest.get("year30"),
        }

    if result:
        await cache_set("macro", "indicators", result, CACHE_TTL_PRICE)
        return str(result)

    return "Economic indicator data unavailable"
