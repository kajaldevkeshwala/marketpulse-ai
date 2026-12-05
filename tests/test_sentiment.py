import pandas as pd
from src.sentiment import aggregate_daily, label_for, score_headlines

def test_labels_follow_vader_thresholds():
    assert label_for(.05) == "Positive"
    assert label_for(-.05) == "Negative"
    assert label_for(0) == "Neutral"

def test_scores_and_removes_duplicate_headlines():
    data = pd.DataFrame({"headline":["Company reports record profit", "Company reports record profit"], "published_at":["2025-01-01T10:00:00Z"]*2})
    assert len(score_headlines(data)) == 1

def test_daily_aggregation_has_one_observation_per_day():
    data = pd.DataFrame({"headline":["great earnings", "bad outlook"], "published_at":["2025-01-01T10:00:00Z", "2025-01-01T11:00:00Z"]})
    assert len(aggregate_daily(score_headlines(data))) == 1

def test_market_cutoff_assigns_after_market_news_to_next_calendar_day():
    data=pd.DataFrame({"headline":["pre market", "during market", "after market"],"published_at":["2025-01-03T02:00:00Z","2025-01-03T08:00:00Z","2025-01-03T09:30:00Z"]})
    scored=score_headlines(data).set_index("headline")
    assert scored.loc["pre market","trade_date"] == pd.Timestamp("2025-01-03")
    assert scored.loc["during market","trade_date"] == pd.Timestamp("2025-01-03")
    assert scored.loc["after market","trade_date"] == pd.Timestamp("2025-01-04")

def test_missing_news_is_not_converted_to_neutral_observation():
    assert aggregate_daily(score_headlines(pd.DataFrame(columns=["headline","published_at"]))).empty
