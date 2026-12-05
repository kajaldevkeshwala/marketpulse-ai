"""MarketPulse AI Streamlit dashboard."""
import os
from datetime import datetime, timezone
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv

from src.analysis import correlations, match_next_trading_returns, plain_english
from src.news_provider import fetch_news
from src.sentiment import aggregate_daily, score_headlines
from src.stock_data import fetch_prices

load_dotenv()
st.set_page_config(page_title="MarketPulse AI", page_icon="◈", layout="wide")
st.markdown("""<style>
 .stApp { background:#071322; color:#e7edf7; } [data-testid='stSidebar'] {background:#0b1c31;}
 div[data-testid='stMetric'] {background:#0e2239;border:1px solid #1d3a58;border-radius:12px;padding:12px;}
 h1,h2,h3 {color:#f1f5f9;} .stCaption {color:#aabbd0;}
</style>""", unsafe_allow_html=True)

WATCHLIST = {"ITC Ltd": "ITC.NS", "Reliance Industries": "RELIANCE.NS", "Tata Consultancy Services": "TCS.NS", "Infosys": "INFY.NS", "HDFC Bank": "HDFCBANK.NS"}

@st.cache_data(ttl=900, show_spinner=False)
def load_prices(ticker, period): return fetch_prices(ticker, period)

@st.cache_data(ttl=900, show_spinner=False)
def load_news(ticker, key): return fetch_news(ticker, key)

with st.sidebar:
    st.header("MarketPulse AI")
    choice = st.selectbox("Company", list(WATCHLIST), index=0)
    custom = st.text_input("Or enter a Yahoo Finance ticker", value=WATCHLIST[choice], help="Indian NSE examples end in .NS, e.g. ITC.NS.")
    period_label = st.selectbox("Analysis period", ["1 month", "3 months", "6 months", "1 year"], index=2)
    period = {"1 month":"1mo", "3 months":"3mo", "6 months":"6mo", "1 year":"1y"}[period_label]
    if st.button("↻ Refresh live data", use_container_width=True):
        load_prices.clear(); load_news.clear(); st.rerun()
    st.divider()
    st.caption("Sentiment model")
    st.write("VADER (rule-based compound score from −1 to +1)")
    st.caption("Data sources")
    st.write("Alpha Vantage News & Sentiment · Yahoo Finance via yfinance")
    st.caption("Prices can be delayed. This is educational research, not investment advice.")

ticker = custom.strip().upper()
api_key = os.getenv("ALPHA_VANTAGE_API_KEY", "")
with st.spinner("Loading available market data…"):
    prices, price_error = load_prices(ticker, period)
    news, news_error = load_news(ticker, api_key)
scored = score_headlines(news)
daily = aggregate_daily(scored)
matched = match_next_trading_returns(daily, prices)
stats = correlations(matched)

st.title("MarketPulse AI")
st.caption(f"Financial news sentiment & stock analytics · Last refreshed: {datetime.now().strftime('%d %b %Y, %H:%M local')}")
if not api_key:
    st.info("Live-news setup: copy `.env.example` to `.env`, add your free Alpha Vantage key, then refresh. No headlines are fabricated while the key is absent.")
if price_error: st.warning(price_error)
if news_error and api_key: st.warning(f"News provider: {news_error}")

latest_price = prices.iloc[-1] if not prices.empty else None
latest_date = latest_price["Date"].strftime("%d %b %Y") if latest_price is not None else "Unavailable"
change = latest_price.get("return_pct") if latest_price is not None else None
overview = st.columns(5)
overview[0].metric("Selected security", ticker)
overview[1].metric("Latest close", f"₹{latest_price['Close']:,.2f}" if latest_price is not None else "—", f"{change:+.2f}%" if pd.notna(change) else None)
overview[2].metric("Live headlines", f"{len(scored):,}")
overview[3].metric("Average daily sentiment", f"{daily['daily_sentiment'].mean():+.3f}" if not daily.empty else "—")
overview[4].metric("Latest price date", latest_date)

st.divider()
left, right = st.columns((1.35, 1))
with left:
    st.subheader("Stock price analysis")
    if not prices.empty:
        chart = go.Figure()
        chart.add_trace(go.Scatter(x=prices["Date"], y=prices["Close"], mode="lines", line=dict(color="#46d5c8", width=2), name="Close"))
        chart.update_layout(template="plotly_dark", height=350, margin=dict(l=10,r=10,t=25,b=10), paper_bgcolor="#071322", plot_bgcolor="#071322", yaxis_title="Price")
        st.plotly_chart(chart, use_container_width=True)
        st.caption(f"Latest available close: {latest_date}. Prices are not represented as real-time.")
        volume = px.bar(prices, x="Date", y="Volume", template="plotly_dark", color_discrete_sequence=["#335d92"])
        volume.update_layout(height=190, margin=dict(l=10,r=10,t=20,b=10), paper_bgcolor="#071322", plot_bgcolor="#071322", title="Daily trading volume")
        st.plotly_chart(volume, use_container_width=True)
with right:
    st.subheader("Sentiment analysis")
    if not daily.empty:
        trend = px.line(daily, x="date", y="daily_sentiment", markers=True, template="plotly_dark", color_discrete_sequence=["#f7b84b"])
        trend.add_hline(y=0, line_dash="dot", line_color="#8294ac")
        trend.update_layout(height=255, margin=dict(l=10,r=10,t=20,b=10), paper_bgcolor="#071322", plot_bgcolor="#071322", title="Average sentiment by eligible day")
        st.plotly_chart(trend, use_container_width=True)
        counts = scored["sentiment"].value_counts().reindex(["Positive","Neutral","Negative"], fill_value=0)
        st.bar_chart(counts, color="#46d5c8")
    else:
        st.info("Sentiment charts appear once live news is available.")

st.divider()
st.subheader("Live financial news")
filter_value = st.radio("Filter", ["All", "Positive", "Neutral", "Negative"], horizontal=True)
visible = scored if filter_value == "All" else scored[scored["sentiment"] == filter_value]
if visible.empty:
    st.info("No headlines match this filter. Live headlines appear here after Alpha Vantage is configured and returns coverage.")
else:
    table = visible[["headline", "source", "published_at", "sentiment", "compound", "url"]].copy()
    table["published_at"] = table["published_at"].dt.tz_convert("Asia/Kolkata").dt.strftime("%d %b %Y, %H:%M IST")
    st.dataframe(table, use_container_width=True, hide_index=True, column_config={"url": st.column_config.LinkColumn("Article", display_text="Open article"), "compound": st.column_config.NumberColumn("Compound", format="%+.3f")})

st.divider()
st.subheader("Sentiment versus next-trading-day returns")
st.caption("Each point is one aggregate daily sentiment score. News published after 15:00 IST is assigned to the next calendar day; the analysis then uses the first subsequent available trading session. This reduces, but cannot eliminate, timing ambiguity and look-ahead bias.")
if not matched.empty:
    scatter = px.scatter(matched, x="daily_sentiment", y="next_day_return_pct", hover_data=["date", "next_trade_date", "headline_count"], trendline="ols", template="plotly_dark", color_discrete_sequence=["#a78bfa"])
    scatter.update_layout(height=390, paper_bgcolor="#071322", plot_bgcolor="#071322", xaxis_title="Daily VADER compound sentiment", yaxis_title="Next trading-day return (%)")
    st.plotly_chart(scatter, use_container_width=True)
metrics = st.columns(4)
metrics[0].metric("Matched observations", stats["n"])
metrics[1].metric("Pearson r", f"{stats['pearson']:.3f}" if stats["pearson"] is not None else "Need 3+")
metrics[2].metric("Spearman ρ", f"{stats['spearman']:.3f}" if stats["spearman"] is not None else "Need 3+")
metrics[3].metric("Pearson p-value", f"{stats['pearson_p']:.3f}" if stats["pearson_p"] is not None else ("Install SciPy" if stats["n"] >= 3 else "Need 3+"))
st.info(plain_english(stats))
st.caption("Limitations: headline coverage may be incomplete for Indian securities; VADER is a general English-language model; correlations do not establish causation; market moves reflect many factors beyond news.")
