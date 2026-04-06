"""
Portfolio Orchestrator — Agent-as-Tool pattern with strict FMP MCP dependency.

The orchestrator hands the portfolio data to the Master Strategist, which
autonomously decides which sub-agents to invoke.

The orchestrator manages:
1. MCP server lifecycle (connect/disconnect)
2. Building the portfolio brief for the strategist
3. Progress reporting via WebSocket
4. Error handling (fail-fast if MCP is unavailable)
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Callable, Optional

from agents import Runner, RunConfig

from backend.models.portfolio import Portfolio, Holding, HoldingType
from backend.models.agent_outputs import FullAnalysisResult, PortfolioRecommendation, StockAnalysisResult
from backend.agents.master_strategist import create_master_strategist
from backend.tools.mcp_servers import get_fmp_mcp

logger = logging.getLogger(__name__)


class PortfolioOrchestrator:
    """
    Orchestrates the multi-agent analysis pipeline using Agent-as-Tool pattern.

    The Master Strategist (GPT-5.4) is the central intelligence — it decides
    which sub-agents to call, when, and how to synthesise the results.

    This orchestrator is MCP-only: analysis fails immediately if the FMP MCP
    server cannot be connected.
    """

    def __init__(self, progress_callback: Optional[Callable] = None):
        self.progress_callback = progress_callback

    async def _report_progress(self, stage: str, detail: str, pct: int = 0):
        """Send progress update to the callback (for WebSocket streaming)."""
        progress = {
            "stage": stage,
            "detail": detail,
            "pct": pct,
            "timestamp": datetime.now().isoformat(),
        }
        logger.info(f"[{pct}%] {stage}: {detail}")
        if self.progress_callback:
            await self.progress_callback(progress)

    def _build_portfolio_brief(self, portfolio: Portfolio) -> str:
        """
        Build a comprehensive portfolio brief for the Master Strategist.

        This gives the strategist all the context it needs to decide which
        agents to invoke and in what order.
        """
        sections = []
        sections.append(f"# Portfolio Analysis Request — {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")

        # Overview
        sections.append("## Portfolio Overview")
        sections.append(f"- **Total Value:** £{portfolio.total_value:,.2f}")
        sections.append(f"- **Holdings:** {len(portfolio.holdings)} ({portfolio.num_stocks} stocks, {portfolio.num_etfs} ETFs)")
        sections.append("")

        # Holdings table
        sections.append("## Holdings Detail")
        sections.append("| # | Ticker | Name | Type | Value (£) | Allocation % | P/L % |")
        sections.append("|---|--------|------|------|-----------|-------------|-------|")

        for i, h in enumerate(portfolio.holdings, 1):
            pnl_marker = "📈" if h.profit_loss_pct >= 0 else "📉"
            sections.append(
                f"| {i} | **{h.ticker}** | {h.name} | {h.holding_type.value} | "
                f"{h.current_value:,.2f} | {h.allocation_pct}% | "
                f"{pnl_marker} {h.profit_loss_pct:+.1f}% |"
            )

        sections.append("")

        # Stocks list (for ETF overlap check)
        stocks = [h for h in portfolio.holdings if h.holding_type != HoldingType.ETF]
        if stocks:
            stock_tickers = ", ".join(h.ticker for h in stocks)
            sections.append(f"**Individual stocks in portfolio:** {stock_tickers}")
            sections.append("")

        # Risk context
        sections.append("## Risk Context for Assessment")
        weights_str = ", ".join(
            f"{h.ticker}:{h.allocation_pct / 100:.4f}" for h in portfolio.holdings
        )
        sections.append(f"- **Weights (ticker:weight):** {weights_str}")
        sections.append(f"- **Top holding:** {portfolio.holdings[0].ticker} at {portfolio.holdings[0].allocation_pct}%")
        sections.append("")

        # Instructions
        sections.append("## Instructions")
        sections.append(
            "Please execute your full analysis pipeline: "
            "(1) macro analysis, "
            "(2) per-holding analysis (fundamentals, technicals, sentiment for stocks; "
            "ETF analysis, technicals, sentiment for ETFs), "
            "(3) portfolio risk assessment, "
            "(4) synthesise into final recommendations."
        )

        return "\n".join(sections)

    async def run_full_analysis(self, portfolio: Portfolio) -> FullAnalysisResult:
        """
        Execute the complete multi-agent analysis pipeline.

        The Master Strategist autonomously orchestrates all sub-agents.
        """
        full_result = FullAnalysisResult(
            portfolio_summary=portfolio.summary(),
            holdings_analyses=[
                StockAnalysisResult(
                    ticker=h.ticker,
                    name=h.name,
                    holding_type=h.holding_type.value,
                    current_value=h.current_value,
                    allocation_pct=h.allocation_pct,
                    profit_loss_pct=h.profit_loss_pct,
                )
                for h in portfolio.holdings
            ],
        )

        await self._report_progress(
            "Orchestrator",
            f"🚀 Starting analysis of {len(portfolio.holdings)} holdings...",
            5,
        )

        # Build the portfolio brief
        brief = self._build_portfolio_brief(portfolio)

        await self._report_progress(
            "Orchestrator",
            "📋 Portfolio brief compiled. Waking up the Master Strategist...",
            10,
        )

        # Strict MCP-only mode: fail immediately if MCP cannot be reached.
        try:
            async with get_fmp_mcp() as fmp_server:
                await self._report_progress(
                    "MCP",
                    "🔌 Connected to FMP MCP Server (253+ financial tools)",
                    15,
                )
                strategist = create_master_strategist(mcp_servers=[fmp_server])
                result = await self._run_strategist(strategist, brief)
        except Exception as mcp_error:
            await self._report_progress(
                "MCP",
                "❌ FMP MCP connection failed — aborting analysis (MCP-only mode)",
                100,
            )
            raise RuntimeError(f"FMP MCP connection failed: {mcp_error}") from mcp_error

        # Store the recommendation
        if result:
            full_result.recommendation = result
            await self._report_progress(
                "Complete",
                "🎉 Analysis complete! Recommendations ready.",
                100,
            )
        else:
            await self._report_progress(
                "Error",
                "❌ Master Strategist failed to produce recommendations.",
                100,
            )

        return full_result

    async def _run_strategist(
        self,
        strategist,
        brief: str,
    ) -> Optional[PortfolioRecommendation]:
        """Run the Master Strategist agent with the portfolio brief."""
        await self._report_progress(
            "Master Strategist",
            "🧠 GPT-5.4 is orchestrating specialist agents...",
            20,
        )

        max_attempts = 3
        for attempt in range(1, max_attempts + 1):
            try:
                result = await Runner.run(
                    strategist,
                    brief,
                )

                if result and result.final_output:
                    return result.final_output

                logger.error("Master Strategist returned no output")
                return None

            except Exception as e:
                error_text = str(e).lower()
                is_rate_limited = "rate limit" in error_text or "429" in error_text
                if is_rate_limited and attempt < max_attempts:
                    backoff = 2 ** attempt
                    logger.warning(
                        "Master Strategist hit rate limit (attempt %s/%s). Retrying in %ss.",
                        attempt,
                        max_attempts,
                        backoff,
                    )
                    await asyncio.sleep(backoff)
                    continue

                logger.error(f"Master Strategist execution failed: {e}", exc_info=True)
                return None

        return None
