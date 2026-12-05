import pandas as pd
from src import database

def test_article_key_is_stable():
    assert database.article_key("https://EXAMPLE.com/a", "one") == database.article_key("https://example.com/a", "two")

def test_price_roundtrip(tmp_path):
    old=database.DB_PATH; database.DB_PATH=tmp_path / "test.sqlite3"
    try:
        data=pd.DataFrame({"Date":pd.to_datetime(["2024-01-02"]),"Open":[1],"High":[2],"Low":[.5],"Close":[1.5],"Volume":[10]})
        database.upsert_prices("TEST",data)
        assert len(database.cached_prices("TEST",pd.Timestamp("2024-01-01"),pd.Timestamp("2024-01-03"))) == 1
    finally: database.DB_PATH=old

def test_recent_listing_coverage_allows_shorter_history(tmp_path):
    old=database.DB_PATH; database.DB_PATH=tmp_path / "coverage.sqlite3"
    try:
        data=pd.DataFrame({"Date":pd.to_datetime(["2024-11-01","2024-11-04"]),"Open":[1,1],"High":[2,2],"Low":[.5,.5],"Close":[1.5,1.6],"Volume":[10,10]})
        database.upsert_prices("NEW.NS",data); database.record_price_coverage("NEW.NS",data)
        cached=database.cached_prices("NEW.NS",pd.Timestamp("2020-01-01"),pd.Timestamp.now().normalize())
        assert database.price_cache_complete("NEW.NS",pd.Timestamp("2020-01-01"),pd.Timestamp("2024-11-06"),cached)
    finally: database.DB_PATH=old

def test_request_cache_only_tracks_successful_completed_work(tmp_path):
    old=database.DB_PATH; database.DB_PATH=tmp_path / "requests.sqlite3"
    try:
        assert not database.cache_is_fresh("rss:test")
        database.mark_request_complete("rss:test",0,10)
        assert database.cache_is_fresh("rss:test")
    finally: database.DB_PATH=old

def test_partial_window_cache_is_not_complete(tmp_path):
    old=database.DB_PATH; database.DB_PATH=tmp_path / "partial.sqlite3"
    try:
        database.mark_request_complete("historical:AAPL:20240101:20240401", 2, 60)
        assert not database.all_requests_fresh(["historical:AAPL:20240101:20240401", "historical:AAPL:20240401:20240701"])
        database.mark_request_complete("historical:AAPL:20240401:20240701", 0, 60)
        assert database.all_requests_fresh(["historical:AAPL:20240101:20240401", "historical:AAPL:20240401:20240701"])
    finally: database.DB_PATH=old
