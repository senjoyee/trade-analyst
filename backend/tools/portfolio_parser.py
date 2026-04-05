"""
Portfolio parser for Trading 212 Excel exports.
Handles: Ticker/Name, Current Value, Profit/Loss %.
Aggregates duplicates from multiple accounts.
"""

import pandas as pd
import re
import logging
from pathlib import Path
from backend.models.portfolio import RawHolding, Holding, Portfolio, HoldingType
from agents import function_tool

logger = logging.getLogger(__name__)

# Common ETF suffixes and known ETF patterns
ETF_KEYWORDS = {"etf", "ucits", "ishares", "vanguard", "spdr", "invesco", "xtrackers",
                "amundi", "lyxor", "wisdomtree", "ark", "global x"}


def _is_likely_etf(name: str, ticker: str) -> bool:
    """Heuristic to determine if a holding is an ETF based on name or ticker patterns."""
    name_lower = name.lower()
    ticker_lower = ticker.lower()
    for keyword in ETF_KEYWORDS:
        if keyword in name_lower or keyword in ticker_lower:
            return True
    # Common ETF ticker patterns (3-5 uppercase letters, no dots)
    if re.match(r"^[A-Z]{3,5}$", ticker) and any(k in name_lower for k in ["fund", "index", "s&p", "ftse", "msci"]):
        return True
    return False


def _normalize_ticker(raw: str) -> str:
    """Normalize a ticker symbol: strip whitespace, uppercase."""
    cleaned = raw.strip().upper()
    # Remove common suffixes like .L (London), .DE (Germany)
    # Keep them actually — they're useful for yfinance
    return cleaned


def _detect_columns(df: pd.DataFrame) -> dict:
    """
    Auto-detect which columns map to ticker/name, value, and P/L%.
    Trading 212 exports can have various column names.
    """
    col_map = {"ticker": None, "value": None, "pnl": None}

    for col in df.columns:
        col_lower = col.strip().lower()
        # Ticker / Name detection
        if any(k in col_lower for k in ["ticker", "symbol", "instrument", "name", "stock"]):
            if col_map["ticker"] is None:
                col_map["ticker"] = col
        # Value detection
        if any(k in col_lower for k in ["current value", "value", "market value", "total", "amount"]):
            if col_map["value"] is None:
                col_map["value"] = col
        # P/L % detection
        if any(k in col_lower for k in ["profit", "loss", "p/l", "p&l", "return", "gain"]):
            if "%" in col_lower or "pct" in col_lower or "percent" in col_lower:
                if col_map["pnl"] is None:
                    col_map["pnl"] = col
            elif col_map["pnl"] is None:
                col_map["pnl"] = col

    return col_map


def parse_excel(file_path: str | Path) -> Portfolio:
    """
    Parse a Trading 212 Excel export and aggregate duplicate holdings.

    Expected format: Ticker/Name | Current Value | Profit/Loss %
    Handles multiple sheets and auto-detects column mappings.
    """
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"Portfolio file not found: {file_path}")

    # Read Excel — try all sheets and concatenate
    if file_path.suffix in (".xlsx", ".xls"):
        all_sheets = pd.read_excel(file_path, sheet_name=None) 
        frames = []
        for sheet_name, df in all_sheets.items():
            if len(df) > 0:
                frames.append(df)
        if not frames:
            raise ValueError("No data found in any sheet")
        df = pd.concat(frames, ignore_index=True)
    elif file_path.suffix == ".csv":
        df = pd.read_csv(file_path)
    else:
        raise ValueError(f"Unsupported file format: {file_path.suffix}")

    # Drop completely empty rows
    df = df.dropna(how="all")

    # Detect columns
    col_map = _detect_columns(df)
    logger.info(f"Detected column mapping: {col_map}")

    if col_map["ticker"] is None:
        # Fallback: use first column
        col_map["ticker"] = df.columns[0]
    if col_map["value"] is None:
        # Try second numeric column
        numeric_cols = df.select_dtypes(include=["number"]).columns
        if len(numeric_cols) >= 1:
            col_map["value"] = numeric_cols[0]
        else:
            raise ValueError("Cannot detect 'Current Value' column")
    if col_map["pnl"] is None:
        numeric_cols = df.select_dtypes(include=["number"]).columns
        if len(numeric_cols) >= 2:
            col_map["pnl"] = numeric_cols[1]

    # Parse raw holdings
    raw_holdings: list[RawHolding] = []
    for _, row in df.iterrows():
        ticker_or_name = str(row[col_map["ticker"]]).strip()
        if not ticker_or_name or ticker_or_name.lower() == "nan":
            continue

        try:
            value = float(row[col_map["value"]])
        except (ValueError, TypeError):
            logger.warning(f"Skipping row with invalid value: {ticker_or_name}")
            continue

        pnl = 0.0
        if col_map["pnl"] is not None:
            try:
                pnl_raw = row[col_map["pnl"]]
                if isinstance(pnl_raw, str):
                    pnl_raw = pnl_raw.replace("%", "").replace(",", "").strip()
                pnl = float(pnl_raw)
            except (ValueError, TypeError):
                pass

        raw_holdings.append(RawHolding(
            ticker_or_name=ticker_or_name,
            current_value=value,
            profit_loss_pct=pnl
        ))

    # ─── Aggregate duplicates ────────────────────────────────
    aggregated: dict[str, dict] = {}
    for rh in raw_holdings:
        key = _normalize_ticker(rh.ticker_or_name)
        if key in aggregated:
            existing = aggregated[key]
            # Weighted average P/L %
            total_val = existing["value"] + rh.current_value
            if total_val > 0:
                existing["pnl"] = (
                    (existing["value"] * existing["pnl"] +
                     rh.current_value * rh.profit_loss_pct) / total_val
                )
            existing["value"] = total_val
        else:
            aggregated[key] = {
                "original_name": rh.ticker_or_name,
                "value": rh.current_value,
                "pnl": rh.profit_loss_pct,
            }

    # Build holdings list
    holdings: list[Holding] = []
    total_value = 0.0

    for ticker, data in aggregated.items():
        h_type = HoldingType.ETF if _is_likely_etf(data["original_name"], ticker) else HoldingType.STOCK
        holding = Holding(
            ticker=ticker,
            name=data["original_name"],
            holding_type=h_type,
            current_value=round(data["value"], 2),
            profit_loss_pct=round(data["pnl"], 2),
        )
        holdings.append(holding)
        total_value += data["value"]

    # Sort by value descending
    holdings.sort(key=lambda h: h.current_value, reverse=True)

    portfolio = Portfolio(
        holdings=holdings,
        total_value=round(total_value, 2),
        num_stocks=sum(1 for h in holdings if h.holding_type == HoldingType.STOCK),
        num_etfs=sum(1 for h in holdings if h.holding_type == HoldingType.ETF),
        num_unknown=sum(1 for h in holdings if h.holding_type == HoldingType.UNKNOWN),
    )
    portfolio.compute_allocations()

    logger.info(
        f"Parsed portfolio: {len(holdings)} holdings, "
        f"total value: {total_value:.2f}, "
        f"{portfolio.num_stocks} stocks, {portfolio.num_etfs} ETFs"
    )

    return portfolio


def parse_csv_text(csv_text: str) -> Portfolio:
    """Parse CSV text content (for API upload)."""
    import io
    df = pd.read_csv(io.StringIO(csv_text))
    # Save to temp file and parse
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="w") as f:
        df.to_csv(f.name, index=False)
        return parse_excel(f.name)
