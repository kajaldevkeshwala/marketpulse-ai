"""VADER sentiment scoring and daily aggregation."""
import pandas as pd
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

_analyzer = SentimentIntensityAnalyzer()
NSE_CUTOFF_HOUR = 15

def label_for(score: float) -> str:
    if score >= 0.05:
        return "Positive"
    if score <= -0.05:
        return "Negative"
    return "Neutral"

def score_headlines(news: pd.DataFrame) -> pd.DataFrame:
    """Return de-duplicated headlines with VADER compound sentiment."""
    columns = ["headline", "source", "published_at", "url"]
    if news is None or news.empty:
        return pd.DataFrame(columns=columns + ["compound", "sentiment", "trade_date"])
    result = news.copy()
    for column in columns:
        if column not in result:
            result[column] = pd.NA
    result = result.dropna(subset=["headline"]).drop_duplicates(subset=["headline"], keep="first")
    result["published_at"] = pd.to_datetime(result["published_at"], utc=True, errors="coerce")
    # A missing timestamp cannot be aligned safely, so exclude it rather than
    # silently treating it as neutral or assigning it to an arbitrary day.
    result = result.dropna(subset=["published_at"])
    result["compound"] = result["headline"].astype(str).map(lambda text: _analyzer.polarity_scores(text)["compound"])
    result["sentiment"] = result["compound"].map(label_for)
    # 15:00 IST is the documented conservative cutoff. Headlines at/after it
    # are eligible only for the following calendar day; the matcher finds the
    # next actual session, so weekends and exchange holidays are skipped.
    local_time = result["published_at"].dt.tz_convert("Asia/Kolkata")
    result["trade_date"] = local_time.dt.normalize().dt.tz_localize(None)
    result["after_cutoff"] = local_time.dt.hour >= NSE_CUTOFF_HOUR
    result.loc[result["after_cutoff"], "trade_date"] += pd.Timedelta(days=1)
    return result.sort_values("published_at", ascending=False).reset_index(drop=True)

def aggregate_daily(scored: pd.DataFrame) -> pd.DataFrame:
    if scored is None or scored.empty:
        return pd.DataFrame(columns=["date", "daily_sentiment", "headline_count", "positive_count", "neutral_count", "negative_count", "match_on_or_after"])
    grouped = scored.groupby("trade_date", dropna=True)
    daily = grouped.agg(daily_sentiment=("compound", "mean"), headline_count=("headline", "size"), match_on_or_after=("after_cutoff", "max")).reset_index(names="date")
    counts = pd.crosstab(scored["trade_date"], scored["sentiment"]).reindex(columns=["Positive", "Neutral", "Negative"], fill_value=0)
    counts.columns = ["positive_count", "neutral_count", "negative_count"]
    return daily.merge(counts, left_on="date", right_index=True, how="left").sort_values("date").reset_index(drop=True)
