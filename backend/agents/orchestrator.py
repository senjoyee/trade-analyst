"""
Portfolio Orchestrator — fan-out/fan-in pattern for parallel agent execution.

Execution order:
1. [PARALLEL] Macro Agent + per-stock agents (Fundamental, Technical, Sentiment) + ETF agents
2. [SEQUENTIAL] Risk Assessment Agent (needs all individual results)
3. [SEQUENTIAL] Master Strategist (needs everything)
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Callable, Optional

from agents import Runner

from backend.models.portfolio import Portfolio, Holding, HoldingType
from backend.models.agent_outputs import (
    FundamentalAnalysis,
    TechnicalAnalysis,
    NewsSentimentAnalysis,
    MacroGeopoliticalAnalysis,
    ETFAnalysis,
    RiskAssessment,
    PortfolioRecommendation,
    StockAnalysisResult,
    FullAnalysisResult,
)
from backend.agents.fundamental import fundamental_agent
from backend.agents.technical import technical_agent
from backend.agents.news_sentiment import news_sentiment_agent
from backend.agents.macro_geopolitical import macro_geopolitical_agent
from backend.agents.etf_decomposer import etf_decomposer_agent
from backend.agents.risk_assessor import risk_assessor_agent
from backend.agents.master_strategist import master_strategist_agent

logger = logging.getLogger(__name__)


class PortfolioOrchestrator:
    """
    Orchestrates the multi-agent analysis pipeline.
    Manages parallel execution and progress reporting.
    """

    def __init__(self, progress_callback: Optional[Callable] = None):
        self.progress_callback = progress_callback
        self._total_steps = 0
        self._completed_steps = 0

    async def _report_progress(self, stage: str, detail: str):
        """Send progress update to the callback (for WebSocket streaming)."""
        self._completed_steps += 1
        progress = {
            "stage": stage,
            "detail": detail,
            "completed": self._completed_steps,
            "total": self._total_steps,
            "pct": round((self._completed_steps / max(self._total_steps, 1)) * 100),
            "timestamp": datetime.now().isoformat(),
        }
        logger.info(f"[{progress['pct']}%] {stage}: {detail}")
        if self.progress_callback:
            await self.progress_callback(progress)

    async def _analyse_stock(self, holding: Holding) -> StockAnalysisResult:
        """Run Fundamental, Technical, and Sentiment agents for a single stock."""
        ticker = holding.ticker
        result = StockAnalysisResult(
            ticker=ticker,
            name=holding.name,
            holding_type=holding.holding_type.value,
        )

        # Run three agents in parallel for this stock
        prompt = f"Analyse the stock {ticker} ({holding.name}). Current value: {holding.current_value}, P/L: {holding.profit_loss_pct}%."

        tasks = [
            Runner.run(fundamental_agent, prompt),
            Runner.run(technical_agent, f"Perform technical analysis on {ticker}"),
            Runner.run(news_sentiment_agent, f"Analyse recent news and sentiment for {ticker} ({holding.name})"),
        ]

        try:
            results = await asyncio.gather(*tasks, return_exceptions=True)

            # Fundamental
            if not isinstance(results[0], Exception):
                result.fundamental = results[0].final_output
                await self._report_progress("Fundamental", f"✅ {ticker} — {result.fundamental.valuation_verdict}")
            else:
                logger.error(f"Fundamental analysis failed for {ticker}: {results[0]}")
                await self._report_progress("Fundamental", f"⚠️ {ticker} — analysis failed")

            # Technical
            if not isinstance(results[1], Exception):
                result.technical = results[1].final_output
                await self._report_progress("Technical", f"✅ {ticker} — {result.technical.technical_verdict}")
            else:
                logger.error(f"Technical analysis failed for {ticker}: {results[1]}")
                await self._report_progress("Technical", f"⚠️ {ticker} — analysis failed")

            # Sentiment
            if not isinstance(results[2], Exception):
                result.sentiment = results[2].final_output
                await self._report_progress("Sentiment", f"✅ {ticker} — {result.sentiment.overall_sentiment}")
            else:
                logger.error(f"Sentiment analysis failed for {ticker}: {results[2]}")
                await self._report_progress("Sentiment", f"⚠️ {ticker} — analysis failed")

        except Exception as e:
            logger.error(f"Parallel agent execution failed for {ticker}: {e}")

        return result

    async def _analyse_etf(self, holding: Holding, stock_tickers: list[str]) -> StockAnalysisResult:
        """Run ETF Decomposition + Sentiment agents for an ETF holding."""
        ticker = holding.ticker
        result = StockAnalysisResult(
            ticker=ticker,
            name=holding.name,
            holding_type="etf",
        )

        stock_list = ", ".join(stock_tickers)
        etf_prompt = (
            f"Analyse the ETF {ticker} ({holding.name}). "
            f"The user's portfolio also contains these individual stocks: {stock_list}. "
            f"Check for any overlap between the ETF's holdings and these stocks."
        )
        sentiment_prompt = f"Analyse recent news and sentiment for the ETF {ticker} ({holding.name})"

        tasks = [
            Runner.run(etf_decomposer_agent, etf_prompt),
            Runner.run(news_sentiment_agent, sentiment_prompt),
        ]

        try:
            results = await asyncio.gather(*tasks, return_exceptions=True)

            if not isinstance(results[0], Exception):
                result.etf = results[0].final_output
                await self._report_progress("ETF Decomposition", f"✅ {ticker} — {result.etf.category}")
            else:
                logger.error(f"ETF decomposition failed for {ticker}: {results[0]}")
                await self._report_progress("ETF Decomposition", f"⚠️ {ticker} — analysis failed")

            if not isinstance(results[1], Exception):
                result.sentiment = results[1].final_output
                await self._report_progress("Sentiment", f"✅ {ticker} — {result.sentiment.overall_sentiment}")
            else:
                logger.error(f"ETF sentiment analysis failed for {ticker}: {results[1]}")

        except Exception as e:
            logger.error(f"ETF analysis failed for {ticker}: {e}")

        return result

    async def run_full_analysis(self, portfolio: Portfolio) -> FullAnalysisResult:
        """
        Execute the complete multi-agent analysis pipeline.

        Phase 1 (parallel): Macro + per-holding analyses
        Phase 2 (sequential): Risk assessment
        Phase 3 (sequential): Master strategist synthesis
        """
        stocks = [h for h in portfolio.holdings if h.holding_type != HoldingType.ETF]
        etfs = [h for h in portfolio.holdings if h.holding_type == HoldingType.ETF]
        stock_tickers = [h.ticker for h in stocks]

        # Calculate total steps for progress tracking
        # Each stock = 3 agents, each ETF = 2 agents, + 1 macro + 1 risk + 1 strategist
        self._total_steps = (len(stocks) * 3) + (len(etfs) * 2) + 3
        self._completed_steps = 0

        full_result = FullAnalysisResult(
            portfolio_summary=portfolio.summary(),
        )

        # ═══════════════════════════════════════════════════════
        #  PHASE 1: Parallel execution — Macro + Individual Holdings
        # ═══════════════════════════════════════════════════════
        await self._report_progress("Orchestrator", f"Starting analysis of {len(portfolio.holdings)} holdings...")

        # Macro analysis (runs once)
        macro_task = Runner.run(
            macro_geopolitical_agent,
            "Provide a comprehensive analysis of current macroeconomic conditions and geopolitical risks affecting global equity markets."
        )

        # Stock analyses (parallel per-stock, each stock running 3 agents in parallel)
        stock_tasks = [self._analyse_stock(h) for h in stocks]

        # ETF analyses
        etf_tasks = [self._analyse_etf(h, stock_tickers) for h in etfs]

        # Run everything in parallel
        all_tasks = [macro_task] + stock_tasks + etf_tasks
        all_results = await asyncio.gather(*all_tasks, return_exceptions=True)

        # Extract macro result
        if not isinstance(all_results[0], Exception):
            full_result.macro_analysis = all_results[0].final_output
            await self._report_progress("Macro Analysis", "✅ Macro & geopolitical assessment complete")
        else:
            logger.error(f"Macro analysis failed: {all_results[0]}")
            await self._report_progress("Macro Analysis", "⚠️ Macro analysis failed")

        # Collect all holding analyses
        for i, res in enumerate(all_results[1:]):
            if not isinstance(res, Exception):
                full_result.holdings_analyses.append(res)

        # ═══════════════════════════════════════════════════════
        #  PHASE 2: Risk Assessment (needs all individual results)
        # ═══════════════════════════════════════════════════════
        all_tickers = [h.ticker for h in portfolio.holdings]
        weights_str = ",".join([f"{h.ticker}:{h.allocation_pct / 100:.4f}" for h in portfolio.holdings])

        risk_prompt = (
            f"Assess the risk profile of this portfolio:\n"
            f"Holdings: {', '.join(all_tickers)}\n"
            f"Weights (ticker:weight): {weights_str}\n"
            f"Total portfolio value: {portfolio.total_value}\n"
            f"Number of holdings: {len(portfolio.holdings)}\n"
            f"Top holding allocation: {portfolio.holdings[0].allocation_pct}% in {portfolio.holdings[0].ticker}\n"
        )

        try:
            risk_result = await Runner.run(risk_assessor_agent, risk_prompt)
            full_result.risk_assessment = risk_result.final_output
            await self._report_progress("Risk Assessment", "✅ Portfolio risk assessment complete")
        except Exception as e:
            logger.error(f"Risk assessment failed: {e}")
            await self._report_progress("Risk Assessment", "⚠️ Risk assessment failed")

        # ═══════════════════════════════════════════════════════
        #  PHASE 3: Master Strategist Synthesis
        # ═══════════════════════════════════════════════════════
        strategist_input = self._compile_strategist_input(portfolio, full_result)

        try:
            strategist_result = await Runner.run(master_strategist_agent, strategist_input)
            full_result.recommendation = strategist_result.final_output
            await self._report_progress("Master Strategist", "✅ Final recommendations ready!")
        except Exception as e:
            logger.error(f"Master strategist failed: {e}")
            await self._report_progress("Master Strategist", "⚠️ Strategy synthesis failed")

        return full_result

    def _compile_strategist_input(self, portfolio: Portfolio, result: FullAnalysisResult) -> str:
        """Compile all agent outputs into a comprehensive brief for the Master Strategist."""
        sections = []
        sections.append(f"# Portfolio Analysis Brief — {datetime.now().strftime('%Y-%m-%d')}\n")
        sections.append(f"## Portfolio Overview")
        sections.append(f"Total Value: {portfolio.total_value}")
        sections.append(f"Holdings: {len(portfolio.holdings)} ({portfolio.num_stocks} stocks, {portfolio.num_etfs} ETFs)\n")

        # Macro context
        if result.macro_analysis:
            sections.append("## Macroeconomic & Geopolitical Context")
            sections.append(result.macro_analysis.model_dump_json(indent=2))
            sections.append("")

        # Per-holding analyses
        sections.append("## Individual Holdings Analysis")
        for analysis in result.holdings_analyses:
            sections.append(f"\n### {analysis.ticker} ({analysis.name}) — {analysis.holding_type}")
            # Find allocation
            holding = next((h for h in portfolio.holdings if h.ticker == analysis.ticker), None)
            if holding:
                sections.append(f"Allocation: {holding.allocation_pct}% | Value: {holding.current_value} | P/L: {holding.profit_loss_pct}%")

            if analysis.fundamental:
                sections.append(f"**Fundamental:** {analysis.fundamental.model_dump_json()}")
            if analysis.technical:
                sections.append(f"**Technical:** {analysis.technical.model_dump_json()}")
            if analysis.sentiment:
                sections.append(f"**Sentiment:** {analysis.sentiment.model_dump_json()}")
            if analysis.etf:
                sections.append(f"**ETF Analysis:** {analysis.etf.model_dump_json()}")

        # Risk assessment
        if result.risk_assessment:
            sections.append("\n## Portfolio Risk Assessment")
            sections.append(result.risk_assessment.model_dump_json(indent=2))

        return "\n".join(sections)
