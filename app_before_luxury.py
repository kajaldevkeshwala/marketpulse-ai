
"""MarketPulse AI — Financial news sentiment and stock analytics."""

from datetime import datetime

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.analysis import correlations, match_next_trading_returns, plain_english
from src.news_provider import fetch_news
from src.sentiment import aggregate_daily, score_headlines
from src.stock_data import fetch_prices


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="MarketPulse AI",
    page_icon="📈",
    layout="wide",
)

st.markdown(
    """
    <style>
        .stApp {
            background: #071322;
            color: #e7edf7;
        }
        [data-testid="stSidebar"] {
            background: #0b1c31;
        }
        div[data-testid="stMetric"] {
            background: #0e2239;
            border: 1px solid #1d3a58;
            border-radius: 12px;
            padding: 12px;
        }
        h1, h2, h3 {
            color: #f1f5f9;
        }
        .stCaption {
            color: #aabbd0;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------
# CACHED DATA FUNCTIONS
# --------------------------------------------------

@st.cache_data(ttl=900, show_spinner=False)
def load_prices(ticker, period):
    return fetch_prices(ticker, period)


@st.cache_data(ttl=900, show_spinner=False)
def load_news(ticker):
    return fetch_news(ticker)


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:
    st.header("MarketPulse AI")

    custom = st.text_input(
        "Enter any Yahoo Finance ticker",
        value="ITC.NS",
        placeholder="e.g. SWIGGY.NS, RELIANCE.NS, AAPL",
        help="Enter any valid Yahoo Finance ticker.",
    )

    period_label = st.selectbox(
        "Analysis period",
        ["1 month", "3 months", "6 months", "1 year"],
        index=2,
    )

    period_options = {
        "1 month": "1mo",
        "3 months": "3mo",
        "6 months": "6mo",
        "1 year": "1y",
    }
    period = period_options[period_label]

    if st.button("Refresh live data", use_container_width=True):
        load_prices.clear()
        load_news.clear()
        st.rerun()

    st.divider()
    st.caption("SENTIMENT MODEL")
    st.write("VADER — rule-based sentiment scoring")

    st.caption("DATA SOURCES")
    st.write("Google News RSS")
    st.write("Yahoo Finance via yfinance")

    st.divider()
    st.caption(
        "Prices may be delayed. This dashboard is for educational "
        "research, not investment advice."
    )


# --------------------------------------------------
# TICKER VALIDATION
# --------------------------------------------------

ticker = custom.strip().upper()

if not ticker:
    st.warning("Please enter a Yahoo Finance ticker.")
    st.stop()


# --------------------------------------------------
# DATA LOADING
# --------------------------------------------------

with st.spinner(f"Loading data for {ticker}..."):
    try:
        prices, price_error = load_prices(ticker, period)
    except Exception as exc:
        prices = pd.DataFrame()
        price_error = f"Stock data error: {exc}"

    try:
        news, news_error = load_news(ticker)
    except Exception as exc:
        news = pd.DataFrame(
            columns=["headline", "source", "published_at", "url"]
        )
        news_error = f"News data error: {exc}"


# --------------------------------------------------
# SENTIMENT AND RETURN ANALYSIS
# --------------------------------------------------

try:
    scored = score_headlines(news)
    daily = aggregate_daily(scored)
    matched = match_next_trading_returns(daily, prices)
    stats = correlations(matched)

except Exception as exc:
    st.error(f"Analysis error: {exc}")
    st.stop()


# --------------------------------------------------
# DASHBOARD HEADER
# --------------------------------------------------

st.title("MarketPulse AI")

st.caption(
    "Financial news sentiment and stock analytics"
    f" · Last refreshed: {datetime.now().strftime('%d %b %Y, %H:%M')}"
)

if price_error:
    st.warning(f"Stock data: {price_error}")

if news_error:
    st.warning(f"News provider: {news_error}")


# --------------------------------------------------
# KEY METRICS
# --------------------------------------------------

latest_price = prices.iloc[-1] if not prices.empty else None

latest_date = (
    latest_price["Date"].strftime("%d %b %Y")
    if latest_price is not None
    else "Unavailable"
)

change = (
    latest_price.get("return_pct")
    if latest_price is not None
    else None
)

average_sentiment = (
    daily["daily_sentiment"].mean()
    if not daily.empty
    else None
)

overview = st.columns(5)

overview[0].metric("Selected security", ticker)

overview[1].metric(
    "Latest close",
    (
        f"{latest_price['Close']:,.2f}"
        if latest_price is not None
        else "Unavailable"
    ),
    (
        f"{change:+.2f}%"
        if change is not None and pd.notna(change)
        else None
    ),
)

overview[2].metric("News headlines", f"{len(scored):,}")

overview[3].metric(
    "Average daily sentiment",
    (
        f"{average_sentiment:+.3f}"
        if average_sentiment is not None
        and pd.notna(average_sentiment)
        else "Unavailable"
    ),
)

overview[4].metric("Latest price date", latest_date)


# --------------------------------------------------
# STOCK PRICE ANALYSIS
# --------------------------------------------------

st.divider()

left, right = st.columns((1.35, 1))

with left:
    st.subheader("Stock price analysis")

    if not prices.empty:
        chart = go.Figure()

        chart.add_trace(
            go.Scatter(
                x=prices["Date"],
                y=prices["Close"],
                mode="lines",
                line=dict(color="#46d5c8", width=2),
                name="Closing price",
            )
        )

        chart.update_layout(
            template="plotly_dark",
            height=350,
            margin=dict(l=10, r=10, t=25, b=10),
            paper_bgcolor="#071322",
            plot_bgcolor="#071322",
            yaxis_title="Closing price",
            xaxis_title="Date",
        )

        st.plotly_chart(chart, use_container_width=True)

        st.caption(f"Latest available price date: {latest_date}")

        if "Volume" in prices.columns:
            volume = px.bar(
                prices,
                x="Date",
                y="Volume",
                template="plotly_dark",
                color_discrete_sequence=["#335d92"],
            )

            volume.update_layout(
                height=190,
                margin=dict(l=10, r=10, t=20, b=10),
                paper_bgcolor="#071322",
                plot_bgcolor="#071322",
                title="Daily trading volume",
            )

            st.plotly_chart(volume, use_container_width=True)

    else:
        st.info("Stock price data is currently unavailable.")


# --------------------------------------------------
# SENTIMENT ANALYSIS
# --------------------------------------------------

with right:
    st.subheader("Sentiment analysis")

    if not daily.empty:
        trend = px.line(
            daily,
            x="date",
            y="daily_sentiment",
            markers=True,
            template="plotly_dark",
            color_discrete_sequence=["#f7b84b"],
        )

        trend.add_hline(
            y=0,
            line_dash="dot",
            line_color="#8294ac",
        )

        trend.update_layout(
            height=255,
            margin=dict(l=10, r=10, t=20, b=10),
            paper_bgcolor="#071322",
            plot_bgcolor="#071322",
            title="Average sentiment by day",
            xaxis_title="Date",
            yaxis_title="Sentiment score",
        )

        st.plotly_chart(trend, use_container_width=True)

        counts = (
            scored["sentiment"]
            .value_counts()
            .reindex(
                ["Positive", "Neutral", "Negative"],
                fill_value=0,
            )
        )

        st.caption("Headline sentiment distribution")
        st.bar_chart(counts, color="#46d5c8")

    else:
        st.info("Sentiment charts appear when news is available.")


# --------------------------------------------------
# FINANCIAL NEWS
# --------------------------------------------------

st.divider()
st.subheader("Financial news")

st.caption(
    "Headlines are collected through Google News RSS. "
    "Coverage and relevance may vary by ticker."
)

filter_value = st.radio(
    "Filter headlines",
    ["All", "Positive", "Neutral", "Negative"],
    horizontal=True,
)

visible = (
    scored
    if filter_value == "All"
    else scored[scored["sentiment"] == filter_value]
)

if visible.empty:
    st.info(
        "No headlines match this filter. "
        "Google News RSS may have limited coverage for this ticker."
    )

else:
    table = visible[
        [
            "headline",
            "source",
            "published_at",
            "sentiment",
            "compound",
            "url",
        ]
    ].copy()

    table["published_at"] = (
        table["published_at"]
        .dt.tz_convert("Asia/Kolkata")
        .dt.strftime("%d %b %Y, %H:%M IST")
    )

    st.dataframe(
        table,
        use_container_width=True,
        hide_index=True,
        column_config={
            "headline": st.column_config.TextColumn(
                "Headline",
                width="large",
            ),
            "source": "News source",
            "published_at": "Published (IST)",
            "sentiment": "Sentiment",
            "compound": st.column_config.NumberColumn(
                "VADER score",
                format="%+.3f",
            ),
            "url": st.column_config.LinkColumn(
                "Article",
                display_text="Open article",
            ),
        },
    )


# --------------------------------------------------
# SENTIMENT VS NEXT-TRADING-DAY RETURNS
# --------------------------------------------------

st.divider()
st.subheader("Sentiment versus next-trading-day returns")

st.caption(
    "Each observation compares daily news sentiment with the "
    "subsequent available trading session's stock return. "
    "This is exploratory analysis, not proof of causation."
)

if not matched.empty:
    scatter = px.scatter(
        matched,
        x="daily_sentiment",
        y="next_day_return_pct",
        hover_data=[
            "date",
            "next_trade_date",
            "headline_count",
        ],
        template="plotly_dark",
        color_discrete_sequence=["#a78bfa"],
    )

    scatter.update_layout(
        height=390,
        paper_bgcolor="#071322",
        plot_bgcolor="#071322",
        xaxis_title="Daily VADER sentiment",
        yaxis_title="Next trading-day return (%)",
    )

    st.plotly_chart(scatter, use_container_width=True)

else:
    st.info(
        "Not enough matched news and trading observations "
        "are available for this analysis yet."
    )


# --------------------------------------------------
# CORRELATION STATISTICS
# --------------------------------------------------

metrics = st.columns(4)

metrics[0].metric("Matched observations", stats["n"])

metrics[1].metric(
    "Pearson correlation",
    (
        f"{stats['pearson']:.3f}"
        if stats["pearson"] is not None
        else "Need 3+"
    ),
)

metrics[2].metric(
    "Spearman correlation",
    (
        f"{stats['spearman']:.3f}"
        if stats["spearman"] is not None
        else "Need 3+"
    ),
)

metrics[3].metric(
    "Pearson p-value",
    (
        f"{stats['pearson_p']:.3f}"
        if stats["pearson_p"] is not None
        else (
            "Install SciPy"
            if stats["n"] >= 3
            else "Need 3+"
        )
    ),
)

st.info(plain_english(stats))


# --------------------------------------------------
# METHODOLOGY AND LIMITATIONS
# --------------------------------------------------

with st.expander("Methodology and limitations"):
    st.markdown(
        """
        **Data sources**
        - Stock prices: Yahoo Finance through yfinance.
        - Financial news: Google News RSS.
        - Sentiment analysis: VADER.

        **Limitations**
        - Google News may return incomplete or unrelated headlines.
        - VADER is a general English-language sentiment model,
          not a finance-specific model.
        - News sentiment does not necessarily predict stock returns.
        - Correlation does not establish causation.
        - Stock prices may be delayed.
        - Market movements are influenced by many factors beyond news.
        """
    )

st.caption("MarketPulse AI | Educational financial research project")
