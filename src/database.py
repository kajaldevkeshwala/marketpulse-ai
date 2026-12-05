"""SQLite persistence for MarketPulse historical research."""
from __future__ import annotations
import hashlib
import sqlite3
from pathlib import Path
import pandas as pd

DB_PATH = Path("data/marketpulse.sqlite3")

def connection(path: Path | None = None) -> sqlite3.Connection:
    path = path or DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS companies (ticker TEXT PRIMARY KEY, name TEXT, exchange TEXT, currency TEXT, website TEXT, updated_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS prices (ticker TEXT, date TEXT, open REAL, high REAL, low REAL, close REAL, volume REAL, collected_at TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(ticker,date));
    CREATE TABLE IF NOT EXISTS price_coverage (ticker TEXT PRIMARY KEY, earliest_available TEXT, latest_available TEXT, checked_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS articles (article_key TEXT PRIMARY KEY, ticker TEXT, headline TEXT, source TEXT, published_at TEXT, url TEXT, collected_at TEXT DEFAULT CURRENT_TIMESTAMP, source_provider TEXT);
    CREATE TABLE IF NOT EXISTS sentiments (
     article_key TEXT PRIMARY KEY,
     compound REAL,
     label TEXT,
     scored_at TEXT DEFAULT CURRENT_TIMESTAMP,
     FOREIGN KEY(article_key) REFERENCES articles(article_key)
);

CREATE TABLE IF NOT EXISTS news_search_cache (
     ticker TEXT,
     search_key TEXT,
     completed_at TEXT DEFAULT CURRENT_TIMESTAMP,
     PRIMARY KEY (ticker, search_key)
);
    CREATE TABLE IF NOT EXISTS request_cache (
     cache_key TEXT PRIMARY KEY, completed_at TEXT DEFAULT CURRENT_TIMESTAMP,
     expires_at TEXT NOT NULL, succeeded INTEGER NOT NULL, result_count INTEGER NOT NULL DEFAULT 0
    );
    CREATE INDEX IF NOT EXISTS idx_prices_ticker_date ON prices(ticker,date);
    CREATE INDEX IF NOT EXISTS idx_articles_ticker_published ON articles(ticker,published_at);
    CREATE INDEX IF NOT EXISTS idx_articles_ticker_url ON articles(ticker,url);
    """)
    return conn

def cache_is_fresh(cache_key: str) -> bool:
    with connection() as conn:
        row=conn.execute("SELECT succeeded FROM request_cache WHERE cache_key=? AND expires_at > CURRENT_TIMESTAMP",(cache_key,)).fetchone()
    return bool(row and row[0])

def mark_request_complete(cache_key: str, result_count: int, ttl_minutes: int) -> None:
    """Record only a completed, successful provider response (including empty results)."""
    with connection() as conn:
        conn.execute("INSERT OR REPLACE INTO request_cache(cache_key,expires_at,succeeded,result_count) VALUES (?,datetime('now', ?),1,?)",(cache_key,f'+{ttl_minutes} minutes',result_count))

def article_key(url: str, headline: str) -> str:
    return hashlib.sha256((url.strip().lower() or headline.strip().lower()).encode()).hexdigest()

def upsert_prices(ticker: str, frame: pd.DataFrame) -> None:
    if frame.empty: return
    rows = frame.copy(); rows["ticker"] = ticker; rows["date"] = pd.to_datetime(rows["Date"]).dt.strftime("%Y-%m-%d")
    cols = {"Open":"open","High":"high","Low":"low","Close":"close","Volume":"volume"}
    for old,new in cols.items(): rows[new] = rows.get(old)
    with connection() as conn: rows[["ticker","date","open","high","low","close","volume"]].to_sql("_prices",conn,index=False,if_exists="replace"); conn.execute("INSERT OR REPLACE INTO prices(ticker,date,open,high,low,close,volume) SELECT ticker,date,open,high,low,close,volume FROM _prices")

def cached_prices(ticker: str, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
    with connection() as conn: data=pd.read_sql_query("SELECT date AS Date, open AS Open, high AS High, low AS Low, close AS Close, volume AS Volume FROM prices WHERE ticker=? AND date BETWEEN ? AND ? ORDER BY date",conn,params=(ticker,start.strftime('%Y-%m-%d'),end.strftime('%Y-%m-%d')))
    if not data.empty: data["Date"]=pd.to_datetime(data["Date"])
    return data

def record_price_coverage(ticker: str, frame: pd.DataFrame) -> None:
    if frame.empty: return
    dates=pd.to_datetime(frame["Date"])
    with connection() as conn:
        conn.execute("INSERT OR REPLACE INTO price_coverage(ticker,earliest_available,latest_available,checked_at) VALUES (?,?,?,CURRENT_TIMESTAMP)", (ticker, dates.min().strftime('%Y-%m-%d'), dates.max().strftime('%Y-%m-%d')))

def price_cache_complete(ticker: str, start: pd.Timestamp, end: pd.Timestamp, cached: pd.DataFrame) -> bool:
    """Whether cache spans the requested range or this ticker's known listing date."""
    if cached.empty: return False
    with connection() as conn: row=conn.execute("SELECT earliest_available,latest_available FROM price_coverage WHERE ticker=?",(ticker,)).fetchone()
    if not row: return False
    earliest, latest=map(pd.Timestamp,row)
    cached_start, cached_end=pd.to_datetime(cached.Date).min(),pd.to_datetime(cached.Date).max()
    required_start=max(pd.Timestamp(start),earliest)
    # Permit weekends/market holidays and delayed daily finalisation.
    required_end=min(pd.Timestamp(end),pd.Timestamp.now().normalize())-pd.Timedelta(days=4)
    return cached_start <= required_start and cached_end >= required_end and latest >= cached_end

def store_articles(ticker: str, news: pd.DataFrame, provider="Google News RSS") -> int:
    if news.empty: return 0
    rows=news.copy(); rows["article_key"]=[article_key(str(u or ''),str(h)) for u,h in zip(rows.url,rows.headline)]; rows["ticker"]=ticker; rows["source_provider"]=provider; rows["published_at"]=pd.to_datetime(rows["published_at"],utc=True,errors="coerce").astype(str)
    with connection() as conn:
        before=conn.total_changes; rows[["article_key","ticker","headline","source","published_at","url","source_provider"]].to_sql("_articles",conn,index=False,if_exists="replace"); conn.execute("INSERT OR IGNORE INTO articles(article_key,ticker,headline,source,published_at,url,source_provider) SELECT article_key,ticker,headline,source,published_at,url,source_provider FROM _articles"); return conn.total_changes-before

def cached_articles(ticker: str, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
    with connection() as conn: data=pd.read_sql_query("SELECT headline,source,published_at,url FROM articles WHERE ticker=? AND published_at BETWEEN ? AND ? ORDER BY published_at DESC",conn,params=(ticker,start.tz_localize('UTC').isoformat(),end.tz_localize('UTC').isoformat()))
    if not data.empty: data["published_at"]=pd.to_datetime(data["published_at"],utc=True)
    return data

def news_coverage(ticker: str) -> dict:
    with connection() as conn:
        summary=conn.execute("SELECT COUNT(*), MIN(published_at), MAX(published_at) FROM articles WHERE ticker=?",(ticker,)).fetchone()
        years=conn.execute("SELECT substr(published_at,1,4), COUNT(*) FROM articles WHERE ticker=? GROUP BY 1 ORDER BY 1",(ticker,)).fetchall()
    return {"total":summary[0],"earliest":summary[1],"latest":summary[2],"by_year":dict(years)}

def news_search_completed(ticker: str, search_key: str, max_age_minutes: int = 30) -> bool:
    with connection() as conn:
        row = conn.execute(
            """
            SELECT completed_at
            FROM news_search_cache
            WHERE ticker = ? AND search_key = ?
            """,
            (ticker, search_key),
        ).fetchone()

    if not row:
        return False

    age = pd.Timestamp.now() - pd.Timestamp(row[0])
    return age.total_seconds() < max_age_minutes * 60


def mark_news_search_completed(ticker: str, search_key: str) -> None:
    with connection() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO news_search_cache
            (ticker, search_key, completed_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            """,
            (ticker, search_key),
        )

