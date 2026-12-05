"""Stock-price provider isolated from the dashboard."""
import pandas as pd
import yfinance as yf
from src.database import cached_prices, upsert_prices, record_price_coverage, price_cache_complete

def fetch_prices(ticker: str, period: str = "6mo") -> tuple[pd.DataFrame, str | None]:
    try:
        data = yf.download(ticker, period=period, interval="1d", auto_adjust=True, progress=False, threads=False)
    except Exception as exc:  # network/provider failures should not stop the UI
        return pd.DataFrame(), f"Could not retrieve prices: {exc}"
    if data.empty:
        return pd.DataFrame(), "No price data was returned. Check the ticker or try again later."
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)
    data = data.reset_index()
    data["Date"] = pd.to_datetime(data["Date"]).dt.tz_localize(None)
    data["return_pct"] = data["Close"].pct_change() * 100
    return data, None

def fetch_historical_prices(ticker: str, years: int = 5) -> tuple[pd.DataFrame, str | None]:
    """Fetch up to five years of daily OHLCV, preferring complete SQLite cache."""
    end=pd.Timestamp.now(tz="UTC").tz_localize(None).normalize(); start=end-pd.DateOffset(years=years)
    cached=cached_prices(ticker,start,end)
    if price_cache_complete(ticker,start,end,cached):
        cached["return_pct"]=cached.Close.pct_change()*100; return cached,None
    try:
        raw=yf.download(ticker,start=start.date(),end=(end+pd.Timedelta(days=1)).date(),interval="1d",auto_adjust=True,progress=False,threads=False)
        if isinstance(raw.columns,pd.MultiIndex): raw.columns=raw.columns.get_level_values(0)
        if raw.empty: return cached,"Yahoo Finance returned no historical data."
        raw=raw.reset_index(); raw["Date"]=pd.to_datetime(raw.Date).dt.tz_localize(None); upsert_prices(ticker,raw); record_price_coverage(ticker,raw)
        raw["return_pct"]=raw.Close.pct_change()*100; return raw,None
    except Exception as exc: return cached,f"Historical price retrieval failed: {exc}"
