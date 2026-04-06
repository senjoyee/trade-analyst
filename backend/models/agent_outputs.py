"""
Pydantic structured output schemas for each specialist agent.
These schemas enforce deterministic, parseable JSON from the LLM.
"""

from __future__ import annotations
from pydantic import BaseModel, Field
from typing import Literal, Optional


# ─── Fundamental Analyst ──────────────────────────────────────

class FundamentalAnalysis(BaseModel):
    ticker: str
    company_name: str
    sector: str = ""
    market_cap: str = ""
    valuation_verdict: Literal["Undervalued", "Fair Value", "Overvalued"] = "Fair Value"
    financial_health: Literal["Strong", "Moderate", "Weak"] = "Moderate"
    growth_outlook: Literal["Accelerating", "Stable", "Decelerating", "Declining"] = "Stable"
    key_metrics: dict = Field(default_factory=dict, description="P/E, P/B, ROE, D/E, FCF yield, revenue growth")
    analyst_consensus: str = ""
    bull_case: str = ""
    bear_case: str = ""
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)


# ─── Technical Analyst ────────────────────────────────────────

class TechnicalAnalysis(BaseModel):
    ticker: str
    current_price: float = 0.0
    trend: Literal["Strong Uptrend", "Uptrend", "Sideways", "Downtrend", "Strong Downtrend"] = "Sideways"
    momentum: Literal["Bullish", "Neutral", "Bearish"] = "Neutral"
    rsi_14: float = Field(default=50.0, ge=0.0, le=100.0)
    macd_signal: Literal["Buy", "Neutral", "Sell"] = "Neutral"
    support_level: float = 0.0
    resistance_level: float = 0.0
    volume_trend: str = ""
    technical_verdict: Literal["Strong Buy", "Buy", "Hold", "Sell", "Strong Sell"] = "Hold"
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)


# ─── News & Sentiment ────────────────────────────────────────

class NewsSentimentAnalysis(BaseModel):
    ticker: str
    overall_sentiment: Literal["Very Positive", "Positive", "Neutral", "Negative", "Very Negative"] = "Neutral"
    sentiment_score: float = Field(default=0.0, ge=-1.0, le=1.0)
    key_headlines: list[str] = Field(default_factory=list, max_length=5)
    catalysts: list[str] = Field(default_factory=list, description="Upcoming events: earnings, launches, etc.")
    risks_from_news: list[str] = Field(default_factory=list)
    narrative_summary: str = ""
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)


# ─── Macro & Geopolitical ────────────────────────────────────

class MacroGeopoliticalAnalysis(BaseModel):
    market_regime: Literal["Risk-On", "Cautious", "Risk-Off", "Crisis"] = "Cautious"
    interest_rate_outlook: str = ""
    inflation_trend: str = ""
    key_geopolitical_risks: list[str] = Field(default_factory=list)
    sector_tailwinds: list[str] = Field(default_factory=list)
    sector_headwinds: list[str] = Field(default_factory=list)
    currency_impact: str = ""
    overall_market_outlook: str = ""
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)


# ─── ETF Decomposition ───────────────────────────────────────

class ETFHolding(BaseModel):
    ticker: str
    name: str = ""
    weight: float = 0.0

class ETFAnalysis(BaseModel):
    ticker: str
    etf_name: str = ""
    category: str = ""
    expense_ratio: float = 0.0
    top_10_holdings: list[ETFHolding] = Field(default_factory=list)
    portfolio_overlap: list[str] = Field(default_factory=list, description="Tickers overlapping with portfolio stocks")
    sector_concentration: dict = Field(default_factory=dict)
    recommendation: str = ""
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)


# ─── Risk Assessment ─────────────────────────────────────────

class RiskAssessment(BaseModel):
    portfolio_beta: float = 1.0
    sharpe_ratio: float = 0.0
    max_drawdown_30d: float = 0.0
    concentration_risk: Literal["Low", "Moderate", "High", "Extreme"] = "Moderate"
    top_concentration: str = ""
    correlation_warnings: list[str] = Field(default_factory=list)
    diversification_score: float = Field(default=50.0, ge=0.0, le=100.0)
    var_95: float = Field(default=0.0, description="95% VaR as percentage")
    stress_test_summary: str = ""


# ─── Master Portfolio Strategist ──────────────────────────────

class HoldingRecommendation(BaseModel):
    ticker: str
    name: str
    current_allocation: float = 0.0
    action: Literal["Strong Buy", "Buy", "Hold", "Reduce", "Sell", "Immediate Sell"] = "Hold"
    target_allocation: float = 0.0
    rationale: str = ""
    conviction: Literal["High", "Medium", "Low"] = "Medium"


class PortfolioRecommendation(BaseModel):
    analysis_date: str
    portfolio_health: Literal["Excellent", "Good", "Fair", "Needs Attention", "Critical"] = "Fair"
    holdings_analysis: list[HoldingRecommendation] = Field(default_factory=list)
    immediate_actions: list[str] = Field(default_factory=list, description="Actions to do NOW")
    short_term_actions: list[str] = Field(default_factory=list, description="Next 1-3 months")
    medium_term_actions: list[str] = Field(default_factory=list, description="Next 3-12 months")
    executive_summary: str = ""
    key_risks: list[str] = Field(default_factory=list)
    opportunities: list[str] = Field(default_factory=list)


# ─── Composite Analysis Result ────────────────────────────────

class StockAnalysisResult(BaseModel):
    """Complete analysis for a single holding."""
    ticker: str
    name: str = ""
    holding_type: str = "stock"
    current_value: float = 0.0
    allocation_pct: float = 0.0
    profit_loss_pct: float = 0.0
    fundamental: Optional[FundamentalAnalysis] = None
    technical: Optional[TechnicalAnalysis] = None
    sentiment: Optional[NewsSentimentAnalysis] = None
    etf: Optional[ETFAnalysis] = None


class FullAnalysisResult(BaseModel):
    """Complete portfolio analysis package."""
    portfolio_summary: dict = Field(default_factory=dict)
    macro_analysis: Optional[MacroGeopoliticalAnalysis] = None
    holdings_analyses: list[StockAnalysisResult] = Field(default_factory=list)
    risk_assessment: Optional[RiskAssessment] = None
    recommendation: Optional[PortfolioRecommendation] = None
