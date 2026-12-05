"""Alpha Vantage NEWS_SENTIMENT provider."""
from datetime import datetime, timezone
import os
import pandas as pd
import requests

API_URL = "https://www.alphavantage.co/query"

def fetch_news(ticker: str, api_key: str | None = None, limit: int = 200) -> tuple[pd.DataFrame, str | None]:
    api_key = api_key or os.getenv("ALPHA_VANTAGE_API_KEY")
    if not api_key:
        return pd.DataFrame(columns=["headline", "source", "published_at", "url"]), "Add ALPHA_VANTAGE_API_KEY to .env to load live Alpha Vantage news."
    try:
        response = requests.get(API_URL, params={"function": "NEWS_SENTIMENT", "tickers": ticker.replace(".NS", ""), "apikey": api_key, "limit": limit}, timeout=20)
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError) as exc:
        return pd.DataFrame(), f"News request failed: {exc}"
    if "Information" in payload or "Note" in payload or "Error Message" in payload:
        return pd.DataFrame(), payload.get("Information") or payload.get("Note") or payload.get("Error Message")
    feed = payload.get("feed", [])
    rows = []
    for item in feed:
        published = pd.to_datetime(item.get("time_published"), format="%Y%m%dT%H%M%S", utc=True, errors="coerce")
        rows.append({"headline": item.get("title"), "source": item.get("source"), "published_at": published, "url": item.get("url")})
    return pd.DataFrame(rows), None if rows else "The provider returned no matching headlines for this ticker."
