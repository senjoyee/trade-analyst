"""
Generate a sample Trading 212 portfolio Excel file for testing.
Run: python -m backend.tools.create_sample_portfolio
"""

import pandas as pd
from pathlib import Path


def create_sample():
    data = [
        # Account 1
        {"Instrument": "AAPL", "Current Value (GBP)": 3200.50, "Result (%)": 42.3},
        {"Instrument": "MSFT", "Current Value (GBP)": 2800.00, "Result (%)": 35.8},
        {"Instrument": "GOOGL", "Current Value (GBP)": 1500.75, "Result (%)": 18.2},
        {"Instrument": "AMZN", "Current Value (GBP)": 1200.00, "Result (%)": -5.4},
        {"Instrument": "NVDA", "Current Value (GBP)": 4500.00, "Result (%)": 120.5},
        {"Instrument": "TSLA", "Current Value (GBP)": 800.00, "Result (%)": -12.3},
        {"Instrument": "META", "Current Value (GBP)": 1800.00, "Result (%)": 55.0},
        {"Instrument": "Vanguard S&P 500 UCITS ETF", "Current Value (GBP)": 5000.00, "Result (%)": 22.1},
        {"Instrument": "iShares Core MSCI World UCITS ETF", "Current Value (GBP)": 3500.00, "Result (%)": 15.6},
        {"Instrument": "JPM", "Current Value (GBP)": 900.00, "Result (%)": 28.0},

        # Account 2 (duplicates — simulates multiple Trading 212 accounts)
        {"Instrument": "AAPL", "Current Value (GBP)": 1500.00, "Result (%)": 38.5},
        {"Instrument": "MSFT", "Current Value (GBP)": 1200.00, "Result (%)": 30.2},
        {"Instrument": "NVDA", "Current Value (GBP)": 2000.00, "Result (%)": 95.0},
        {"Instrument": "Vanguard S&P 500 UCITS ETF", "Current Value (GBP)": 2500.00, "Result (%)": 20.3},
        {"Instrument": "AMD", "Current Value (GBP)": 600.00, "Result (%)": -8.2},
    ]

    df = pd.DataFrame(data)
    output_path = Path(__file__).parent.parent.parent / "data" / "sample_portfolio.xlsx"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_excel(output_path, index=False, sheet_name="Portfolio")
    print(f"Sample portfolio saved to: {output_path}")
    print(f"  {len(data)} rows, {len(set(d['Instrument'] for d in data))} unique instruments")
    print(f"  Total value: £{sum(d['Current Value (GBP)'] for d in data):,.2f}")


if __name__ == "__main__":
    create_sample()
