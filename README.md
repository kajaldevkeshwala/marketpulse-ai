# MarketPulse AI

MarketPulse AI is a beginner-friendly Streamlit dashboard for educational financial-news research. It combines Google News RSS headlines, VADER sentiment scoring, and Yahoo Finance price history to explore whether **one daily aggregate of news sentiment** is associated with the following trading day's return. It is not investment advice.

## Historical Intelligence

The Obsidian Edition accepts any Yahoo Finance ticker and supports 1 month through 5 years of daily OHLCV research. Prices and genuinely retrieved RSS articles are stored in local SQLite (`data/marketpulse.sqlite3`) for fast incremental use. Five-year RSS queries are split into cautious quarterly windows and are **not** guaranteed to be complete historical news coverage; the dashboard makes this limitation explicit.

## Research methodology

- **Alignment:** timestamps are converted to IST. A 15:00 IST cutoff applies: headlines at or after the cutoff are assigned to the following calendar day and may use the first session on or after that date. Other daily observations use the first strictly later session. This deliberately avoids same-day returns, while weekends and exchange holidays are skipped when Yahoo Finance has no session row.
- **Missing news:** a day without collected articles has no sentiment observation; it is never converted into zero or “neutral” sentiment. Headline counts and matched-observation counts are reported separately.
- **Statistics:** Pearson and Spearman correlations use only finite matched pairs and require at least three observations with variation in both series. P-values come from SciPy when available. Correlation is descriptive only and neither demonstrates causation nor predictive power.
- **Risk measures:** daily close-to-close returns are decimals internally and displayed as percentages. Annualised realised volatility uses 252 trading days; maximum drawdown uses compounded daily returns.

## Features

- Any valid Yahoo Finance ticker, including Indian NSE symbols such as `RELIANCE.NS` and international symbols such as `AAPL`
- Actual Google News RSS responses only; unavailable coverage is never fabricated
- VADER compound sentiment, labels, deduplication, daily aggregation, histogram/counts, and article links
- yfinance price history, daily returns and volume
- Timing-aware sentiment vs next-trading-day return matching, Pearson/Spearman results, p-value, and plain-English interpretation
- Clear empty states, provider errors, caching, and a manual refresh action

## Project structure

```text
app.py                 Streamlit interface
src/news_provider.py   Google News RSS provider
src/stock_data.py      yfinance provider
src/sentiment.py       VADER scoring and aggregation
src/analysis.py        returns matching and statistics
tests/                 unit tests
```

## Screenshot

Run the dashboard locally to see the live data and interactive Plotly charts. A screenshot is deliberately not packaged because it would risk presenting time-sensitive market information as current.

## Setup on Windows

1. Install Python 3.10 or newer from [python.org](https://www.python.org/downloads/). During setup, tick **Add Python to PATH**.
2. Open PowerShell in this project folder.
3. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

4. Install the packages:

   ```powershell
   pip install -r requirements.txt
   ```

5. Start the app:

   ```powershell
   streamlit run app.py
   ```

The browser should open automatically. Without the API key, price data may still load, while the dashboard explains how to enable genuine live news.

## Tests

```powershell
pytest -q
```

## Publish on GitHub

1. Create an empty GitHub repository named `marketpulse-ai` (do not initialize it with a README).
2. In PowerShell inside this project, run:

   ```powershell
   git init
   git add .
   git commit -m "Build MarketPulse AI dashboard"
   git branch -M main
   git remote add origin https://github.com/YOUR-USERNAME/marketpulse-ai.git
   git push -u origin main
   ```

3. Check that `.env` is not included before you push.

## Deploy on Streamlit Community Cloud

1. Visit [share.streamlit.io](https://share.streamlit.io/), sign in with GitHub, and choose **New app**.
2. Select this repository, branch `main`, and `app.py`.
3. In **Advanced settings → Secrets**, add:

   ```toml
   ALPHA_VANTAGE_API_KEY = "your_key_here"
   ```

4. Deploy. The Community Cloud secret is not stored in GitHub.

## Data and research limitations

- Google News RSS coverage and response availability vary; provider messages are shown in the dashboard.
- Yahoo Finance data may be delayed and is not claimed to be real-time.
- The model is general English VADER, not a finance-specific or multilingual sentiment model.
- News after 15:00 IST is assigned forward before matching; exact dissemination and exchange-session timing can still be uncertain.
- Association is not causation. A correlation can be weak, insignificant, or misleading with small samples.

Future improvements could include a finance-tuned model, exchange calendars, additional transparent news providers, and downloadable research tables.
