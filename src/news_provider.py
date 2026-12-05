
"""Google News RSS provider for any Yahoo Finance ticker."""

from urllib.parse import quote_plus
import xml.etree.ElementTree as ET

import pandas as pd
import requests
import yfinance as yf
from src.database import cached_articles, store_articles, cache_is_fresh, all_requests_fresh, mark_request_complete


def get_company_name(ticker: str) -> str:
    """Find the company name associated with a Yahoo Finance ticker."""
    try:
        info = yf.Ticker(ticker).get_info()
        return (
            info.get("longName")
            or info.get("shortName")
            or ticker
        )
    except Exception:
        return ticker


def fetch_news(
    ticker: str,
    api_key: str | None = None,
    limit: int = 200,
    company: str | None = None,
) -> tuple[pd.DataFrame, str | None]:

    columns = ["headline", "source", "published_at", "url"]

    ticker = ticker.strip().upper()

    if not ticker:
        return pd.DataFrame(columns=columns), "Please enter a ticker."

    cache_key=f"live:{ticker}:{limit}"
    now=pd.Timestamp.now(tz="UTC")
    if cache_is_fresh(cache_key):
        cached=cached_articles(ticker, now-pd.Timedelta(days=14), now+pd.Timedelta(days=1))
        return cached.head(limit), None if not cached.empty else f"No Google News headlines found for {ticker}."
    company = company or get_company_name(ticker)

    # Search using both company name and ticker.
    query = f'"{company}" OR "{ticker}"'
    encoded_query = quote_plus(query)

    rss_url = (
        "https://news.google.com/rss/search?"
        f"q={encoded_query}&hl=en-IN&gl=IN&ceid=IN:en"
    )

    try:
        response = requests.get(
            rss_url,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=20
        )
        response.raise_for_status()

        root = ET.fromstring(response.content)
        rows = []

        for item in root.findall(".//item")[:limit]:
            headline = item.findtext("title", default="").strip()
            article_url = item.findtext("link", default="").strip()
            published = item.findtext("pubDate")
            source_element = item.find("source")

            source = (
                source_element.text.strip()
                if source_element is not None and source_element.text
                else "Google News"
            )

            published_at = pd.to_datetime(
                published, utc=True, errors="coerce"
            )

            if headline and article_url:
                rows.append({
                    "headline": headline,
                    "source": source,
                    "published_at": published_at,
                    "url": article_url,
                })

        news_df = pd.DataFrame(rows, columns=columns)

        # A successful empty feed is cached briefly; failed requests are not.
        if news_df.empty:
            mark_request_complete(cache_key,0,15)
            return news_df, f"No Google News headlines found for {ticker}."

        news_df = news_df.drop_duplicates(subset=["url"])
        news_df = news_df.sort_values(
            "published_at", ascending=False, na_position="last"
        ).reset_index(drop=True)

        store_articles(ticker,news_df)
        mark_request_complete(cache_key,len(news_df),15)
        return news_df, None

    except requests.RequestException as exc:
        return pd.DataFrame(columns=columns), f"News request failed: {exc}"

    except ET.ParseError as exc:
        return pd.DataFrame(columns=columns), f"Could not read RSS response: {exc}"

def fetch_historical_news(ticker: str, start: pd.Timestamp, end: pd.Timestamp, company: str | None = None) -> tuple[pd.DataFrame, str | None]:
    """Collect bounded Google RSS windows and persist actual returned articles.

    Google RSS is not an archive: date terms are queries, not a completeness guarantee.
    The cache avoids repeating windows once results have been collected.
    """
    cached=cached_articles(ticker,start,end)
    windows=[]; cursor=start
    while cursor < end:
        window_end=min(cursor+pd.DateOffset(months=3),end)
        windows.append(f"historical:{ticker}:{cursor:%Y%m%d}:{window_end:%Y%m%d}")
        cursor=window_end
    # A partial cache is not complete: only return stored rows when every
    # quarterly provider window has a successful cache record.
    if all_requests_fresh(windows): return cached,None
    cursor=start
    company=company or get_company_name(ticker); rows=[]; cursor=start
    # Quarterly requests are deliberately rate-conscious; stop after 20 windows (five years).
    while cursor < end:
        window_end=min(cursor+pd.DateOffset(months=3),end)
        query=f'"{company}" OR "{ticker}" after:{cursor:%Y-%m-%d} before:{window_end:%Y-%m-%d}'
        url=f"https://news.google.com/rss/search?q={quote_plus(query)}&hl=en-IN&gl=IN&ceid=IN:en"
        cache_key=f"historical:{ticker}:{cursor:%Y%m%d}:{window_end:%Y%m%d}"
        if cache_is_fresh(cache_key):
            cursor=window_end
            continue
        try:
            root=ET.fromstring(requests.get(url,headers={"User-Agent":"Mozilla/5.0"},timeout=15).content)
            batch_count=0
            for item in root.findall('.//item')[:100]:
                rows.append({"headline":item.findtext('title','').strip(),"source":(item.findtext('source') or 'Google News').strip(),"published_at":pd.to_datetime(item.findtext('pubDate'),utc=True,errors='coerce'),"url":item.findtext('link','').strip()})
                batch_count+=1
            mark_request_complete(cache_key,batch_count,24*60)
        except (requests.RequestException,ET.ParseError): pass
        cursor=window_end
    data=pd.DataFrame(rows,columns=["headline","source","published_at","url"])
    if data.empty: return data,"Google News returned no historical RSS items; coverage is not exhaustive."
    data=data.dropna(subset=['headline']).drop_duplicates(subset=['url','headline']); store_articles(ticker,data)
    return data,None
