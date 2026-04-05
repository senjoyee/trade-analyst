"""
Technical indicator calculations using the `ta` library.
Exposed as @function_tool for the OpenAI Agents SDK.
"""

import logging
import yfinance as yf
import pandas as pd
from agents import function_tool
from backend.tools.cache import cache_get, cache_set
from backend.config import CACHE_TTL_PRICE

logger = logging.getLogger(__name__)


def _compute_indicators(df: pd.DataFrame) -> dict:
    """Compute RSI, MACD, Bollinger Bands, SMA, EMA from OHLCV dataframe."""
    import ta

    close = df["Close"]
    result = {}

    # RSI
    try:
        rsi = ta.momentum.RSIIndicator(close, window=14)
        rsi_values = rsi.rsi().dropna()
        result["rsi_14"] = round(rsi_values.iloc[-1], 2) if len(rsi_values) > 0 else 50.0
    except Exception:
        result["rsi_14"] = 50.0

    # MACD
    try:
        macd = ta.trend.MACD(close)
        macd_line = macd.macd().dropna()
        signal_line = macd.macd_signal().dropna()
        if len(macd_line) > 0 and len(signal_line) > 0:
            result["macd"] = round(macd_line.iloc[-1], 4)
            result["macd_signal_line"] = round(signal_line.iloc[-1], 4)
            result["macd_histogram"] = round(macd_line.iloc[-1] - signal_line.iloc[-1], 4)
            result["macd_verdict"] = "Buy" if result["macd_histogram"] > 0 else "Sell"
        else:
            result["macd_verdict"] = "Neutral"
    except Exception:
        result["macd_verdict"] = "Neutral"

    # Bollinger Bands
    try:
        bb = ta.volatility.BollingerBands(close, window=20)
        result["bb_upper"] = round(bb.bollinger_hband().dropna().iloc[-1], 2)
        result["bb_middle"] = round(bb.bollinger_mavg().dropna().iloc[-1], 2)
        result["bb_lower"] = round(bb.bollinger_lband().dropna().iloc[-1], 2)
        current = close.iloc[-1]
        if current > result["bb_upper"]:
            result["bb_position"] = "Above upper band (overbought)"
        elif current < result["bb_lower"]:
            result["bb_position"] = "Below lower band (oversold)"
        else:
            result["bb_position"] = "Within bands"
    except Exception:
        pass

    # Moving Averages
    try:
        result["sma_20"] = round(close.rolling(window=20).mean().iloc[-1], 2)
        result["sma_50"] = round(close.rolling(window=50).mean().iloc[-1], 2)
        result["sma_200"] = round(close.rolling(window=200).mean().iloc[-1], 2) if len(close) >= 200 else None
        result["ema_12"] = round(close.ewm(span=12).mean().iloc[-1], 2)
        result["ema_26"] = round(close.ewm(span=26).mean().iloc[-1], 2)

        # Golden/Death cross
        if result.get("sma_50") and result.get("sma_200"):
            if result["sma_50"] > result["sma_200"]:
                result["cross_signal"] = "Golden Cross (bullish)"
            else:
                result["cross_signal"] = "Death Cross (bearish)"
    except Exception:
        pass

    # Support and Resistance (simplified: recent low/high)
    try:
        recent = df.tail(30)
        result["support_level"] = round(recent["Low"].min(), 2)
        result["resistance_level"] = round(recent["High"].max(), 2)
    except Exception:
        pass

    # Volume analysis
    try:
        recent_vol = df["Volume"].tail(10).mean()
        avg_vol = df["Volume"].tail(50).mean()
        if avg_vol > 0:
            vol_ratio = recent_vol / avg_vol
            if vol_ratio > 1.5:
                result["volume_trend"] = f"High volume ({vol_ratio:.1f}x average)"
            elif vol_ratio < 0.5:
                result["volume_trend"] = f"Low volume ({vol_ratio:.1f}x average)"
            else:
                result["volume_trend"] = f"Normal volume ({vol_ratio:.1f}x average)"
    except Exception:
        result["volume_trend"] = "Unknown"

    # Current price info
    result["current_price"] = round(close.iloc[-1], 2)
    result["price_change_1m"] = round(((close.iloc[-1] / close.iloc[-22]) - 1) * 100, 2) if len(close) >= 22 else 0
    result["price_change_3m"] = round(((close.iloc[-1] / close.iloc[-66]) - 1) * 100, 2) if len(close) >= 66 else 0

    return result


@function_tool
def calculate_technical_indicators(ticker: str) -> str:
    """
    Calculate comprehensive technical indicators for a stock:
    RSI, MACD, Bollinger Bands, SMA/EMA, support/resistance, volume trend.
    """
    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period="1y")
        if hist.empty or len(hist) < 30:
            return f"Insufficient price data for technical analysis of {ticker}"

        indicators = _compute_indicators(hist)
        indicators["ticker"] = ticker

        return str(indicators)

    except Exception as e:
        return f"Error computing technical indicators for {ticker}: {e}"


@function_tool
def calculate_portfolio_correlation(tickers: str) -> str:
    """
    Calculate correlation matrix for a set of tickers.
    Pass tickers as comma-separated string, e.g. 'AAPL,MSFT,GOOGL'.
    """
    ticker_list = [t.strip() for t in tickers.split(",") if t.strip()]
    if len(ticker_list) < 2:
        return "Need at least 2 tickers for correlation analysis"

    try:
        closes = {}
        for tick in ticker_list[:15]:  # Limit to 15 to keep manageable
            stock = yf.Ticker(tick)
            hist = stock.history(period="6mo")
            if not hist.empty:
                closes[tick] = hist["Close"]

        if len(closes) < 2:
            return "Could not fetch enough price data for correlation analysis"

        df = pd.DataFrame(closes)
        returns = df.pct_change().dropna()
        corr_matrix = returns.corr()

        # Find highly correlated pairs (>0.8)
        high_corr = []
        for i, t1 in enumerate(corr_matrix.columns):
            for j, t2 in enumerate(corr_matrix.columns):
                if i < j:
                    corr_val = corr_matrix.iloc[i, j]
                    if abs(corr_val) > 0.8:
                        high_corr.append({
                            "pair": f"{t1}-{t2}",
                            "correlation": round(corr_val, 3),
                            "warning": "high" if corr_val > 0.8 else "negative",
                        })

        result = {
            "tickers_analyzed": list(closes.keys()),
            "high_correlations": high_corr,
            "avg_correlation": round(corr_matrix.values[corr_matrix.values < 1].mean(), 3),
        }
        return str(result)

    except Exception as e:
        return f"Error computing correlations: {e}"


@function_tool
def calculate_portfolio_risk_metrics(tickers_and_weights: str) -> str:
    """
    Calculate portfolio-level risk metrics: beta, Sharpe ratio, max drawdown, VaR.
    Input format: 'AAPL:0.25,MSFT:0.15,VOO:0.30' (ticker:weight pairs).
    """
    try:
        pairs = tickers_and_weights.split(",")
        holdings = {}
        for p in pairs:
            parts = p.strip().split(":")
            if len(parts) == 2:
                holdings[parts[0].strip()] = float(parts[1].strip())

        if not holdings:
            return "No valid ticker:weight pairs provided"

        # Fetch returns
        portfolio_returns = None
        market = yf.Ticker("SPY").history(period="1y")["Close"].pct_change().dropna()

        for ticker, weight in holdings.items():
            try:
                hist = yf.Ticker(ticker).history(period="1y")["Close"].pct_change().dropna()
                weighted = hist * weight
                if portfolio_returns is None:
                    portfolio_returns = weighted
                else:
                    # Align indices
                    common = portfolio_returns.index.intersection(weighted.index)
                    portfolio_returns = portfolio_returns.loc[common] + weighted.loc[common]
            except Exception:
                continue

        if portfolio_returns is None or len(portfolio_returns) < 30:
            return "Insufficient data for portfolio risk calculations"

        # Beta
        common = portfolio_returns.index.intersection(market.index)
        p_ret = portfolio_returns.loc[common]
        m_ret = market.loc[common]
        covariance = p_ret.cov(m_ret)
        market_var = m_ret.var()
        beta = round(covariance / market_var, 3) if market_var > 0 else 1.0

        # Sharpe Ratio (annualized, risk-free = 4%)
        annual_return = p_ret.mean() * 252
        annual_vol = p_ret.std() * (252 ** 0.5)
        sharpe = round((annual_return - 0.04) / annual_vol, 3) if annual_vol > 0 else 0

        # Max Drawdown (30-day trailing)
        cumulative = (1 + p_ret).cumprod()
        rolling_max = cumulative.rolling(30, min_periods=1).max()
        drawdown = (cumulative - rolling_max) / rolling_max
        max_dd = round(drawdown.min() * 100, 2)

        # VaR 95%
        var_95 = round(p_ret.quantile(0.05) * 100, 2)

        result = {
            "portfolio_beta": beta,
            "sharpe_ratio": sharpe,
            "annualized_return": round(annual_return * 100, 2),
            "annualized_volatility": round(annual_vol * 100, 2),
            "max_drawdown_30d": max_dd,
            "var_95_daily": var_95,
            "num_holdings_analyzed": len(holdings),
        }
        return str(result)

    except Exception as e:
        return f"Error computing portfolio risk metrics: {e}"
