"""Timing-aware daily sentiment / subsequent-session return matching."""
import numpy as np
import pandas as pd

def match_next_trading_returns(daily_sentiment: pd.DataFrame, prices: pd.DataFrame) -> pd.DataFrame:
    """Map one daily score to the close-to-close return of its next available session."""
    empty = pd.DataFrame(columns=["date", "daily_sentiment", "headline_count", "next_trade_date", "next_day_return_pct"])
    if daily_sentiment is None or daily_sentiment.empty or prices is None or prices.empty:
        return empty
    price_days = prices[["Date", "Close"]].dropna().copy().sort_values("Date")
    price_days["Date"] = pd.to_datetime(price_days["Date"]).dt.normalize()
    price_days["next_day_return_pct"] = price_days["Close"].pct_change() * 100
    rows = []
    for _, observation in daily_sentiment.iterrows():
        date = pd.Timestamp(observation["date"]).normalize()
        # After-cutoff groups are shifted to their next eligible calendar date,
        # so that date may itself be the next trading session. Other groups use
        # strict later-than matching to avoid same-day look-ahead bias.
        inclusive = bool(observation.get("match_on_or_after", False))
        following = price_days[price_days["Date"] >= date] if inclusive else price_days[price_days["Date"] > date]
        if following.empty:
            continue
        next_row = following.iloc[0]
        rows.append({"date": date, "daily_sentiment": observation["daily_sentiment"], "headline_count": observation["headline_count"], "next_trade_date": next_row["Date"], "next_day_return_pct": next_row["next_day_return_pct"]})
    if not rows:
        return empty
    return pd.DataFrame(rows).dropna(subset=["next_day_return_pct"])

def correlations(matched: pd.DataFrame) -> dict:
    empty = {"n": 0, "pearson": None, "pearson_p": None, "spearman": None, "spearman_p": None}
    if matched is None or matched.empty: return empty
    valid=matched[["daily_sentiment","next_day_return_pct"]].replace([np.inf,-np.inf],np.nan).dropna()
    n = len(valid)
    if n < 3 or valid["daily_sentiment"].nunique() < 2 or valid["next_day_return_pct"].nunique() < 2:
        return {"n": n, "pearson": None, "pearson_p": None, "spearman": None, "spearman_p": None}
    x, y = valid["daily_sentiment"], valid["next_day_return_pct"]
    pearson_value = x.corr(y, method="pearson")
    spearman_value = x.corr(y, method="spearman")
    try:
        from scipy.stats import pearsonr, spearmanr
        pearson_p = pearsonr(x, y).pvalue
        spearman_p = spearmanr(x, y).pvalue
    except ImportError:
        # The dashboard can still show descriptive correlations if an optional
        # statistical package is unavailable during initial setup.
        pearson_p = spearman_p = None
    return {"n": n, "pearson": pearson_value, "pearson_p": pearson_p, "spearman": spearman_value, "spearman_p": spearman_p}

def plain_english(result: dict) -> str:
    if result["n"] < 3 or result["pearson"] is None:
        return "There are not enough valid and varying matched trading-day observations for a reliable correlation yet."
    r, p = result["pearson"], result["pearson_p"]
    strength = "weak" if abs(r) < 0.3 else "moderate" if abs(r) < 0.6 else "strong"
    direction = "positive" if r > 0 else "negative"
    if p is None:
        return f"The observed relationship is {strength} and {direction} (Pearson r = {r:.2f}). Install the project requirements to calculate a p-value. This is descriptive research, not a prediction or investment signal."
    significance = "statistically significant" if p < 0.05 else "not statistically significant"
    return f"The observed relationship is {strength} and {direction} (Pearson r = {r:.2f}, p = {p:.3f}); it is {significance}. This is descriptive research, not a prediction or investment signal."

def market_risk_metrics(prices: pd.DataFrame) -> dict:
    if prices is None or prices.empty: return {"volatility":None,"max_drawdown":None}
    returns=prices["Close"].pct_change().replace([np.inf,-np.inf],np.nan).dropna()
    if len(returns) < 2: return {"volatility":None,"max_drawdown":None}
    wealth=(1+returns).cumprod(); drawdown=wealth/wealth.cummax()-1
    return {"volatility":returns.std()*(252**.5)*100,"max_drawdown":drawdown.min()*100}

def rolling_correlations(matched: pd.DataFrame, window: int=30) -> pd.DataFrame:
    if matched is None or matched.empty: return pd.DataFrame(columns=["date","rolling_pearson"])
    out=matched.sort_values('date')[["date","daily_sentiment","next_day_return_pct"]].replace([np.inf,-np.inf],np.nan).dropna().copy()
    out["rolling_pearson"]=out.daily_sentiment.rolling(window,min_periods=min(10,window)).corr(out.next_day_return_pct); return out

def sentiment_lag_analysis(daily_sentiment: pd.DataFrame, prices: pd.DataFrame, benchmark_returns: pd.DataFrame | None = None, horizons=(1,2,3,5)) -> pd.DataFrame:
    """Descriptive correlation at future trading-session horizons; no signals are inferred."""
    if daily_sentiment is None or daily_sentiment.empty or prices is None or prices.empty: return pd.DataFrame()
    sessions=prices[["Date","Close"]].dropna().copy(); sessions["Date"]=pd.to_datetime(sessions.Date).dt.normalize(); sessions=sessions.sort_values("Date")
    sessions["return_pct"]=sessions.Close.pct_change()*100
    if benchmark_returns is not None and not benchmark_returns.empty:
        sessions=sessions.merge(benchmark_returns[["Date","abnormal_return_pct"]],on="Date",how="left")
    rows=[]
    for horizon in horizons:
        observations=[]
        for _,obs in daily_sentiment.iterrows():
            date=pd.Timestamp(obs.date).normalize()
            inclusive=bool(obs.get("match_on_or_after", False))
            eligible=sessions[sessions.Date >= date] if inclusive else sessions[sessions.Date > date]
            if len(eligible) >= horizon:
                target=eligible.iloc[horizon-1]; observations.append({"daily_sentiment":obs.daily_sentiment,"return_pct":target.return_pct,"abnormal_return_pct":target.get("abnormal_return_pct")})
        sample=pd.DataFrame(observations); stats=correlations(sample.rename(columns={"return_pct":"next_day_return_pct"})) if not sample.empty else correlations(pd.DataFrame())
        ar_stats=correlations(sample[["daily_sentiment","abnormal_return_pct"]].rename(columns={"abnormal_return_pct":"next_day_return_pct"})) if "abnormal_return_pct" in sample else correlations(pd.DataFrame())
        rows.append({"horizon_sessions":horizon,"n_return":stats["n"],"pearson":stats["pearson"],"spearman":stats["spearman"],"p_value":stats["pearson_p"],"n_abnormal":ar_stats["n"],"abnormal_pearson":ar_stats["pearson"],"abnormal_p_value":ar_stats["pearson_p"]})
    return pd.DataFrame(rows)
