"""Benchmark selection and benchmark-adjusted return calculations."""
from __future__ import annotations
import pandas as pd
from src.stock_data import fetch_historical_prices

def benchmark_for(ticker: str) -> tuple[str, str]:
    """Select a regional index where known; otherwise disclose an S&P 500 proxy."""
    suffixes={".NS":("^NSEI","NIFTY 50"),".L":("^FTSE","FTSE 100"),".T":("^N225","Nikkei 225"),".HK":("^HSI","Hang Seng Index"),".TO":("^GSPTSE","S&P/TSX Composite"),".AX":("^AXJO","S&P/ASX 200")}
    symbol=ticker.upper()
    for suffix,result in suffixes.items():
        if symbol.endswith(suffix): return result
    return ("^GSPC", "S&P 500 (fallback proxy)")

def fetch_benchmark(ticker: str, years: int = 5) -> tuple[pd.DataFrame, str, str | None]:
    symbol,name=benchmark_for(ticker)
    data,error=fetch_historical_prices(symbol,years)
    return data,name,error

def benchmark_adjusted_returns(stock: pd.DataFrame, benchmark: pd.DataFrame) -> pd.DataFrame:
    """Align close-to-close percent returns and calculate AR/CAR in percent units."""
    empty=pd.DataFrame(columns=["Date","stock_return_pct","benchmark_return_pct","abnormal_return_pct","cumulative_abnormal_return_pct"])
    if stock is None or benchmark is None or stock.empty or benchmark.empty: return empty
    left=stock[["Date","Close"]].copy(); right=benchmark[["Date","Close"]].copy()
    left["Date"]=pd.to_datetime(left.Date).dt.normalize(); right["Date"]=pd.to_datetime(right.Date).dt.normalize()
    left["stock_return_pct"]=left.Close.pct_change()*100; right["benchmark_return_pct"]=right.Close.pct_change()*100
    result=left[["Date","stock_return_pct"]].merge(right[["Date","benchmark_return_pct"]],on="Date",how="inner").dropna()
    result["abnormal_return_pct"]=result.stock_return_pct-result.benchmark_return_pct
    result["cumulative_abnormal_return_pct"]=result.abnormal_return_pct.cumsum()
    return result
