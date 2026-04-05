"""
Pydantic data models for portfolio representation.
Handles Trading 212 Excel format: Ticker/Name, Current Value, Profit/Loss %.
Includes duplicate aggregation across multiple accounts.
"""

from __future__ import annotations
from enum import Enum
from pydantic import BaseModel, Field
from typing import Optional


class HoldingType(str, Enum):
    STOCK = "stock"
    ETF = "etf"
    UNKNOWN = "unknown"


class RawHolding(BaseModel):
    """A single row from the uploaded Excel / CSV file."""
    ticker_or_name: str
    current_value: float
    profit_loss_pct: float


class Holding(BaseModel):
    """A resolved and aggregated portfolio holding."""
    ticker: str
    name: str
    holding_type: HoldingType = HoldingType.UNKNOWN
    current_value: float = Field(description="Aggregated current value across accounts")
    profit_loss_pct: float = Field(description="Weighted-average P/L % across accounts")
    allocation_pct: float = Field(default=0.0, description="% of total portfolio")
    sector: Optional[str] = None
    currency: str = "GBP"


class Portfolio(BaseModel):
    """
    Fully parsed and aggregated portfolio.
    Duplicates from multiple Trading 212 accounts are merged.
    """
    holdings: list[Holding] = []
    total_value: float = 0.0
    num_stocks: int = 0
    num_etfs: int = 0
    num_unknown: int = 0

    def compute_allocations(self):
        """Calculate allocation % for each holding."""
        if self.total_value <= 0:
            return
        for h in self.holdings:
            h.allocation_pct = round((h.current_value / self.total_value) * 100, 2)

    def summary(self) -> dict:
        return {
            "total_value": round(self.total_value, 2),
            "num_holdings": len(self.holdings),
            "num_stocks": self.num_stocks,
            "num_etfs": self.num_etfs,
            "top_5": [
                {"ticker": h.ticker, "value": h.current_value, "allocation": h.allocation_pct}
                for h in sorted(self.holdings, key=lambda x: x.current_value, reverse=True)[:5]
            ],
        }
