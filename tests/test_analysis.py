import pandas as pd
from src.analysis import match_next_trading_returns, market_risk_metrics, rolling_correlations, correlations

def test_matches_to_first_subsequent_trading_day():
    daily = pd.DataFrame({"date":[pd.Timestamp("2025-01-03")], "daily_sentiment":[.2], "headline_count":[3]})
    prices = pd.DataFrame({"Date":pd.to_datetime(["2025-01-03", "2025-01-06", "2025-01-07"]), "Close":[100, 110, 108]})
    result = match_next_trading_returns(daily, prices)
    assert result.iloc[0]["next_trade_date"] == pd.Timestamp("2025-01-06")
    assert abs(result.iloc[0]["next_day_return_pct"] - 10) < 1e-9

def test_risk_and_rolling_metrics():
    prices=pd.DataFrame({"Close":[100,110,90,100]})
    assert market_risk_metrics(prices)["max_drawdown"] < 0
    matched=pd.DataFrame({"date":pd.date_range("2024-01-01",periods=12),"daily_sentiment":range(12),"next_day_return_pct":range(12)})
    assert rolling_correlations(matched,10)["rolling_pearson"].notna().any()

def test_weekend_and_holiday_align_to_next_actual_price_session():
    daily=pd.DataFrame({"date":pd.to_datetime(["2025-01-04", "2025-01-26"]),"daily_sentiment":[.1,.2],"headline_count":[1,1]})
    # Monday 6th follows the weekend; Tuesday 28th follows a hypothetical holiday on Monday 27th.
    prices=pd.DataFrame({"Date":pd.to_datetime(["2025-01-03","2025-01-06","2025-01-28"]),"Close":[100,101,103]})
    matched=match_next_trading_returns(daily,prices)
    assert list(matched.next_trade_date) == [pd.Timestamp("2025-01-06"),pd.Timestamp("2025-01-28")]

def test_after_cutoff_group_can_use_its_next_eligible_session():
    daily=pd.DataFrame({"date":[pd.Timestamp("2025-01-03")],"daily_sentiment":[.1],"headline_count":[1],"match_on_or_after":[True]})
    prices=pd.DataFrame({"Date":pd.to_datetime(["2025-01-02","2025-01-03"]),"Close":[100,101]})
    assert match_next_trading_returns(daily,prices).iloc[0].next_trade_date == pd.Timestamp("2025-01-03")

def test_constant_or_invalid_series_do_not_produce_correlation():
    data=pd.DataFrame({"daily_sentiment":[0,0,float('nan'),0],"next_day_return_pct":[1,2,3,4]})
    result=correlations(data)
    assert result["n"] == 3 and result["pearson"] is None
