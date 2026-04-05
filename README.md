# Agentic Stock Portfolio Analyst

A multi-agent AI system that analyses your investment portfolio using GPT-5.4 to deliver comprehensive, actionable investment recommendations.

## Architecture

```
Portfolio Upload → Parser → Orchestrator → 6 Specialist Agents (parallel) → Risk Assessment → Master Strategist → Dashboard
```

### Specialist Agents (GPT-5.4-mini)
- **🔬 Fundamental Analyst** — Valuation, financial health, earnings
- **📈 Technical Analyst** — RSI, MACD, trends, support/resistance
- **📰 News & Sentiment** — Breaking news, catalysts, risk events
- **🌍 Macro & Geopolitical** — Interest rates, inflation, geopolitical risks
- **📊 ETF Decomposer** — Holdings overlap, sector concentration
- **⚠️ Risk Assessor** — Beta, Sharpe, VaR, correlation, concentration

### Master Strategist (GPT-5.4)
Synthesises all agent outputs into per-holding recommendations (Strong Buy → Immediate Sell) with a prioritised action plan.

## Quick Start

### 1. Prerequisites
- Python 3.12+
- OpenAI API key
- Financial Modeling Prep API key (free tier: [financialmodelingprep.com](https://financialmodelingprep.com/))

### 2. Setup

```bash
# Clone and install
cd Stock_Analyst
pip install -r requirements.txt

# Configure API keys
cp .env.example .env
# Edit .env with your keys

# Generate sample portfolio
python -m backend.tools.create_sample_portfolio
```

### 3. Run

```bash
python -m backend.main
```

Open [http://localhost:8000](http://localhost:8000) in your browser.

### 4. Usage
1. Drop your Trading 212 Excel export onto the upload zone
2. Watch the agents work in real-time via the progress feed
3. Explore your results in the interactive dashboard

## Portfolio Format

The parser auto-detects columns from Trading 212 exports:

| Column | Description |
|:-------|:------------|
| Instrument / Ticker / Name | Stock ticker or full name |
| Current Value | Portfolio value in GBP |
| Result (%) / Profit/Loss % | Percentage return |

**Duplicate handling:** If you have the same stock across multiple accounts, values are summed and P/L% is calculated as a weighted average.

## API Endpoints

| Method | Path | Description |
|:-------|:-----|:------------|
| `POST` | `/api/analyse` | Upload portfolio & start analysis |
| `GET` | `/api/analysis/{id}` | Get analysis results |
| `GET` | `/api/analyses` | List all analyses |
| `WS` | `/ws` | Real-time progress streaming |
| `GET` | `/health` | Health check |
| `GET` | `/docs` | OpenAPI documentation |

## Tech Stack

- **Backend:** FastAPI + OpenAI Agents SDK (Responses API)
- **Models:** GPT-5.4 (strategist) + GPT-5.4-mini (extraction)
- **Data:** FMP + yfinance + OpenAI web search
- **Frontend:** Vanilla HTML/CSS/JS + Chart.js
- **Cache:** SQLite (aiosqlite)

## License

Private — for personal use.
