import pandas as pd
from src.benchmark import benchmark_for, benchmark_adjusted_returns
from src.analysis import sentiment_lag_analysis

def test_benchmark_selection_and_abnormal_returns():
    assert benchmark_for("RELIANCE.NS")[0] == "^NSEI"
    assert benchmark_for("AAPL")[0] == "^GSPC"
    assert "fallback proxy" in benchmark_for("AAPL")[1]
    assert benchmark_for("7203.T")[0] == "^N225"
    stock=pd.DataFrame({"Date":pd.to_datetime(["2024-01-01","2024-01-02","2024-01-03"]),"Close":[100,110,121]})
    market=pd.DataFrame({"Date":pd.to_datetime(["2024-01-01","2024-01-02","2024-01-03"]),"Close":[100,105,110.25]})
    result=benchmark_adjusted_returns(stock,market)
    assert round(result.iloc[0].abnormal_return_pct,4) == 5
    assert round(result.iloc[-1].cumulative_abnormal_return_pct,4) == 10

def test_sentiment_lags_use_future_sessions():
    daily=pd.DataFrame({"date":pd.to_datetime(["2024-01-01","2024-01-02","2024-01-03"]),"daily_sentiment":[-.5,0,.5]})
    prices=pd.DataFrame({"Date":pd.date_range("2024-01-01",periods=8),"Close":[100,101,102,103,104,105,106,107]})
    result=sentiment_lag_analysis(daily,prices,horizons=(1,2))
    assert list(result.horizon_sessions) == [1,2]

def test_sentiment_lags_respect_after_cutoff_eligibility():
    daily=pd.DataFrame({"date":[pd.Timestamp("2024-01-03")],"daily_sentiment":[.5],"match_on_or_after":[True]})
    prices=pd.DataFrame({"Date":pd.to_datetime(["2024-01-02","2024-01-03","2024-01-04"]),"Close":[100,110,121]})
    result=sentiment_lag_analysis(daily,prices,horizons=(1,))
    assert result.iloc[0].n_return == 1
