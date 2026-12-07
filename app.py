
"""MarketPulse AI — Obsidian Luxury Edition."""

from datetime import datetime
from io import BytesIO
from urllib.parse import urlparse

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st
import yfinance as yf

from src.analysis import correlations, match_next_trading_returns, plain_english, market_risk_metrics, rolling_correlations
from src.news_provider import fetch_news, fetch_historical_news
from src.sentiment import aggregate_daily, score_headlines
from src.stock_data import fetch_prices, fetch_historical_prices
from src.database import news_coverage
from src.benchmark import fetch_benchmark, benchmark_adjusted_returns


# ==========================================================
# PAGE CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title="MarketPulse AI | Financial Intelligence",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ==========================================================
# PREMIUM VISUAL SYSTEM
# ==========================================================

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@500;600;700&display=swap');

    :root {
        --obsidian: #08090B;
        --panel: #111317;
        --panel-light: #181B20;
        --gold: #D6B878;
        --gold-light: #F0DCA9;
        --muted: #92949A;
        --border: rgba(214,184,120,0.19);
        --white: #F3F0E9;
    }

    .stApp {
        background:
            radial-gradient(ellipse at 50% -15%, rgba(180,145,77,0.13), transparent 42%),
            radial-gradient(ellipse at 100% 65%, rgba(120,94,51,0.07), transparent 35%),
            var(--obsidian);
        color: var(--white);
        font-family: 'DM Sans', sans-serif;
    }

    [data-testid="stHeader"] {
        background: transparent;
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #101114, #090A0C);
        border-right: 1px solid var(--border);
    }

[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] input,
[data-testid="stSidebar"] button,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
    font-family: 'DM Sans', sans-serif;
}

    h1, h2, h3 {
        color: var(--white) !important;
        font-family: 'Playfair Display', serif !important;
        letter-spacing: 0.2px;
    }

    /* Do not style every span: Streamlit's control icons are spans that rely
       on the Material Symbols font. Overriding it renders icon names as text. */
    p, label {
        font-family: 'DM Sans', sans-serif;
    }

    [data-testid="stSidebarUserContent"] {
        padding-top: 0.65rem;
    }

    .block-container {
        padding-top: 2.1rem;
        padding-bottom: 3rem;
        max-width: 1500px;
    }

    /* Ambient background animation */

    .stApp::before {
        content: "";
        position: fixed;
        top: -25%;
        left: 25%;
        width: 55%;
        height: 45%;
        background: radial-gradient(
            ellipse,
            rgba(204,166,91,0.09),
            transparent 70%
        );
        pointer-events: none;
        animation: ambientGlow 12s ease-in-out infinite alternate;
        z-index: 0;
    }

    @keyframes ambientGlow {
        from { transform: translateX(-8%) scale(0.9); opacity: 0.45; }
        to { transform: translateX(12%) scale(1.15); opacity: 0.9; }
    }

    /* Smooth entrance */

    @keyframes reveal {
        from { opacity: 0; transform: translateY(13px); }
        to { opacity: 1; transform: translateY(0); }
    }

    .main .block-container {
        animation: reveal 0.85s ease both;
    }

    /* Brand header */

    .brand {
        font-family: 'Playfair Display', serif;
        font-size: 1.25rem;
        letter-spacing: 3px;
        color: var(--gold-light);
        font-weight: 600;
    }

    .brand-sub {
        color: #85858A;
        font-size: 0.66rem;
        letter-spacing: 2.5px;
        margin-top: 3px;
    }

    .gold-line {
        height: 1px;
        background: linear-gradient(
            90deg,
            transparent,
            rgba(214,184,120,0.65),
            transparent
        );
        margin: 18px 0 24px 0;
    }

    /* Company identity */

    .company-name {
        font-family: 'Playfair Display', serif;
        font-size: 2.05rem;
        color: var(--gold-light);
        font-weight: 600;
        letter-spacing: 0.5px;
    }

    .company-meta {
        color: #A6A6A8;
        font-size: 0.82rem;
        letter-spacing: 0.7px;
    }

    .eyebrow {
        color: var(--gold);
        font-size: 0.68rem;
        letter-spacing: 2.2px;
        text-transform: uppercase;
        font-weight: 600;
    }

    /* Metric cards */

    div[data-testid="stMetric"] {
        background: linear-gradient(145deg, #17191E, #101216);
        border: 1px solid var(--border);
        border-radius: 13px;
        padding: 18px 17px;
        box-shadow: 0 8px 28px rgba(0,0,0,0.22);
        transition: all 0.3s ease;
        animation: reveal 0.8s ease both;
    }

    div[data-testid="stMetric"]:hover {
        border-color: rgba(214,184,120,0.65);
        box-shadow: 0 8px 32px rgba(214,184,120,0.09);
        transform: translateY(-3px);
    }

    div[data-testid="stMetricLabel"] {
        color: #A7A4A0 !important;
        font-size: 0.75rem !important;
    }

    div[data-testid="stMetricValue"] {
        color: var(--gold-light) !important;
        font-family: 'Playfair Display', serif !important;
        font-size: 1.65rem !important;
    }

    /* Panels */

    .lux-panel {
        background:
            linear-gradient(145deg, rgba(40,42,48,0.48), rgba(13,15,18,0.76)),
            radial-gradient(circle at 15% 0%, rgba(240,220,169,0.10), transparent 42%);
        border: 1px solid rgba(214,184,120,0.22);
        border-radius: 15px;
        padding: 19px;
        box-shadow: inset 0 1px 0 rgba(255,255,255,0.08), 0 18px 42px rgba(0,0,0,0.28);
        backdrop-filter: blur(16px) saturate(120%);
        -webkit-backdrop-filter: blur(16px) saturate(120%);
        transition: border-color 0.3s ease, transform 0.3s ease;
    }

    .lux-panel:hover {
        border-color: rgba(214,184,120,0.4);
        transform: translateY(-2px);
    }

    /* Inputs */

    .stTextInput input, .stSelectbox div[data-baseweb="select"] {
        background: linear-gradient(145deg, rgba(44,45,49,0.72), rgba(20,21,24,0.82)) !important;
        color: #F3F0E9 !important;
        border-color: rgba(214,184,120,0.23) !important;
        border-radius: 9px !important;
        box-shadow: inset 0 1px 0 rgba(255,255,255,0.06), 0 8px 20px rgba(0,0,0,0.18);
        backdrop-filter: blur(12px);
    }

    .stTextInput input:focus {
        border-color: var(--gold) !important;
        box-shadow: 0 0 0 1px var(--gold) !important;
    }

    .stButton button {
        background: linear-gradient(110deg, #B99756, #E4CB91) !important;
        color: #17130B !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 700 !important;
        transition: all 0.25s ease !important;
    }

    .stButton button:hover {
        box-shadow: 0 0 22px rgba(214,184,120,0.28);
        transform: translateY(-2px);
    }

    /* News table */

    [data-testid="stDataFrame"] {
        border: 1px solid var(--border);
        border-radius: 12px;
        overflow: hidden;
    }

    /* Radio controls */

    div[role="radiogroup"] label {
        color: #C6C1B6 !important;
    }

    /* Dividers and captions */

    hr {
        border-color: rgba(214,184,120,0.17) !important;
    }

    .stCaption, [data-testid="stCaptionContainer"] {
        color: #898A8F !important;
    }

    /* Expanders */

    [data-testid="stExpander"] {
        border: 1px solid var(--border);
        border-radius: 12px;
        background: #111317;
    }

    /* Status badge */

    .status {
        display: inline-block;
        color: #D8C18C;
        border: 1px solid rgba(214,184,120,0.4);
        background: rgba(214,184,120,0.07);
        padding: 5px 11px;
        border-radius: 30px;
        font-size: 0.67rem;
        letter-spacing: 1.2px;
    }

    /* Liquid-glass-inspired surface treatment: translucent layers, rim light,
       and a compact pill shape without changing Streamlit widget semantics. */
    div[data-testid="stMetric"] {
        background:
            linear-gradient(145deg, rgba(43,45,50,0.64), rgba(17,18,22,0.84)),
            radial-gradient(circle at 10% 0%, rgba(240,220,169,0.10), transparent 45%);
        backdrop-filter: blur(14px) saturate(115%);
        -webkit-backdrop-filter: blur(14px) saturate(115%);
        box-shadow: inset 0 1px 0 rgba(255,255,255,0.07), 0 14px 30px rgba(0,0,0,0.25);
    }

    @media (max-width: 900px) {
        .block-container { padding-top: 1.25rem; }
        .lux-panel { padding: 15px; border-radius: 13px; }
    }

    /* Hide unnecessary Streamlit branding */

    #MainMenu, footer {
        visibility: hidden;
    }

    </style>
    """,
    unsafe_allow_html=True,
)


# ==========================================================
# DATA FUNCTIONS
# ==========================================================

@st.cache_data(ttl=900, show_spinner=False)
def load_prices(ticker, period):
    return fetch_historical_prices(ticker, 5) if period == "5y" else fetch_prices(ticker, period)


@st.cache_data(ttl=900, show_spinner=False)
def load_news(ticker, company_name):
    return fetch_news(ticker, company=company_name)



@st.cache_data(ttl=3600, show_spinner=False)
def get_company_profile(ticker):
    """Retrieve company identity dynamically with robust fallbacks."""
    try:
        info = yf.Ticker(ticker).get_info() or {}

        return {
            "name": info.get("longName") or info.get("shortName") or ticker,
            "website": info.get("website") or "",
            "exchange": info.get("fullExchangeName") or info.get("exchange") or "",
            "currency": info.get("currency") or "",
            "symbol": info.get("symbol") or ticker,
            "country": info.get("country") or "",
            "logo_url": info.get("logo_url") or "",
        }

    except Exception:
        return {
            "name": ticker,
            "website": "",
            "exchange": "",
            "currency": "",
            "symbol": ticker,
            "country": "",
            "logo_url": "",
        }


@st.cache_data(ttl=86400, show_spinner=False)
def load_company_logo(website, ticker="", logo_url=""):
    """Retrieve company logo with multiple favicon fallbacks."""
    candidates = []

    if logo_url:
        candidates.append(logo_url)

    if website:
        domain = urlparse(
            website if website.startswith("http") else f"https://{website}"
        ).netloc

        if domain:
            candidates.extend([
                f"https://www.google.com/s2/favicons?domain={domain}&sz=128",
                f"https://icons.duckduckgo.com/ip3/{domain}.ico",
            ])

    for url in candidates:
        try:
            response = requests.get(
                url,
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=8,
            )

            if (
                response.ok
                and response.headers.get("Content-Type", "").startswith("image/")
                and len(response.content) >= 256
            ):
                return response.content

        except Exception:
            continue

    return None


# ==========================================================
# HELPER FUNCTIONS
# ==========================================================

def currency_symbol(currency):
    symbols = {
        "INR": "₹",
        "USD": "$",
        "GBP": "£",
        "EUR": "€",
        "JPY": "¥",
        "AED": "د.إ",
        "CAD": "C$",
        "AUD": "A$",
    }
    return symbols.get(currency, f"{currency} " if currency else "")


def format_price(value, currency):
    if value is None or pd.isna(value):
        return "Unavailable"

    return f"{currency_symbol(currency)}{value:,.2f}"


def display_date(value):
    if value is None or pd.isna(value):
        return "Unavailable"

    return pd.Timestamp(value).strftime("%d %b %Y")


def make_chart_layout(fig, height=330):
    fig.update_layout(
        template="plotly_dark",
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="DM Sans, sans-serif",
            color="#B9B6AF",
            size=11,
        ),
        margin=dict(l=12, r=12, t=25, b=12),
        hoverlabel=dict(
            bgcolor="#191A1D",
            bordercolor="#D6B878",
            font_color="#F3E8D0",
        ),
        xaxis=dict(
            showgrid=False,
            zeroline=False,
            color="#92949A",
        ),
        yaxis=dict(
            gridcolor="rgba(255,255,255,0.07)",
            zeroline=False,
            color="#92949A",
        ),
        transition=dict(duration=650, easing="cubic-in-out"),
    )
    return fig


# ==========================================================
# SIDEBAR
# ==========================================================

with st.sidebar:
    st.markdown(
        """
        <div style="padding:4px 0 18px 0">
            <div class="brand">◈ MARKETPULSE</div>
            <div class="brand-sub">FINANCIAL INTELLIGENCE</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="eyebrow">Market explorer</div>', unsafe_allow_html=True)

    custom = st.text_input(
        "Company ticker",
        value="ITC.NS",
        placeholder="e.g. SWIGGY.NS, AAPL",
        help="Enter any valid Yahoo Finance ticker.",
    )

    period_label = st.selectbox(
        "Analysis period",
        ["1 month", "3 months", "6 months", "1 year", "2 years", "5 years"],
        index=2,
    )

    period_options = {
        "1 month": "1mo",
        "3 months": "3mo",
        "6 months": "6mo",
        "1 year": "1y",
        "2 years": "2y",
        "5 years": "5y",
    }

    period = period_options[period_label]

    st.markdown("<br>", unsafe_allow_html=True)

    refresh = st.button("↻  Refresh market data", use_container_width=True)

    if refresh:
        load_prices.clear()
        load_news.clear()
        get_company_profile.clear()
        load_company_logo.clear()
        st.rerun()


    st.caption("OBSIDIAN EDITION · V1.0")
    st.caption("Educational purposes only, not investment advice.")


# ==========================================================
# INPUT VALIDATION
# ==========================================================

ticker = custom.strip().upper()

if not ticker:
    st.warning("Enter a valid Yahoo Finance ticker to continue.")
    st.stop()


# ==========================================================
# LOAD COMPANY PROFILE
# ==========================================================

with st.spinner("Identifying company..."):
    profile = get_company_profile(ticker)

company_name = profile["name"]
currency = profile["currency"]
exchange = profile["exchange"]

logo = load_company_logo(
    profile["website"],
    ticker,
    profile.get("logo_url", "")
)

# ==========================================================
# LOAD MARKET DATA
# ==========================================================

with st.spinner(f"Connecting to market intelligence for {ticker}..."):

    try:
        prices, price_error = load_prices(ticker, period)
    except Exception as exc:
        prices = pd.DataFrame()
        price_error = f"Price data unavailable: {exc}"

    try:
        benchmark_prices, benchmark_name, benchmark_error = fetch_benchmark(ticker, 5 if period == "5y" else 1)
    except Exception as exc:
        benchmark_prices, benchmark_name, benchmark_error = pd.DataFrame(), "Benchmark", f"Benchmark unavailable: {exc}"

    try:
        news, news_error = load_news(ticker, company_name)
        if period == "5y":
            historical, historical_error = fetch_historical_news(ticker, pd.Timestamp.now().normalize()-pd.DateOffset(years=5), pd.Timestamp.now().normalize(), company_name)
            if not historical.empty: news=historical
            if historical_error: news_error=historical_error
    except Exception as exc:
        news = pd.DataFrame(
            columns=["headline", "source", "published_at", "url"]
        )
        news_error = f"News data unavailable: {exc}"


# ==========================================================
# SENTIMENT AND ANALYTICS
# ==========================================================

try:
    scored = score_headlines(news)
    daily = aggregate_daily(scored)

    # Keep sentiment analysis within the selected stock-price period.
    if not prices.empty and not daily.empty:
        start_date = pd.to_datetime(prices["Date"]).min().normalize()
        end_date = pd.to_datetime(prices["Date"]).max().normalize()

        daily = daily[
            (pd.to_datetime(daily["date"]) >= start_date)
            & (pd.to_datetime(daily["date"]) <= end_date)
        ].copy()

        scored = scored[
            (pd.to_datetime(scored["trade_date"]) >= start_date)
            & (pd.to_datetime(scored["trade_date"]) <= end_date)
        ].copy()

    matched = match_next_trading_returns(daily, prices)
    stats = correlations(matched)
    risk = market_risk_metrics(prices)
    rolling = rolling_correlations(matched)
    benchmark_returns = benchmark_adjusted_returns(prices, benchmark_prices)

except Exception as exc:
    st.error(f"Analysis could not be completed: {exc}")
    st.stop()


# ==========================================================
# MAIN BRAND HEADER
# ==========================================================

st.markdown(
    """
    <div style="display:flex;justify-content:space-between;align-items:center">
        <div>
            <div class="eyebrow">MARKET INTELLIGENCE TERMINAL</div>
            <div style="font-size:0.78rem;color:#77797E;margin-top:5px">
                EQUITY RESEARCH · NEWS ANALYTICS · SENTIMENT
            </div>
        </div>
    </div>
    <div class="gold-line"></div>
    """,
    unsafe_allow_html=True,
)


# ==========================================================
# COMPANY IDENTITY
# ==========================================================

logo_col, identity_col, date_col = st.columns([0.8, 4.4, 1.8])

with logo_col:
    if logo:
        st.image(logo, width=72)
    else:
        initials = "".join(
            word[0] for word in company_name.split()[:2] if word
        ).upper() or "MP"

        st.markdown(
            f"""
            <div style="
                width:66px;height:66px;
                display:flex;align-items:center;justify-content:center;
                border:1px solid rgba(214,184,120,0.55);
                border-radius:15px;
                background:linear-gradient(145deg,#28231A,#111214);
                color:#E7CE97;
                font-family:'Playfair Display',serif;
                font-size:25px;
                box-shadow:0 0 24px rgba(214,184,120,0.08);
            ">{initials}</div>
            """,
            unsafe_allow_html=True,
        )

with identity_col:
    st.markdown(
        f"""
        <div class="company-name">{ticker}</div>
        <div class="company-meta">
            {company_name} &nbsp; · &nbsp; {exchange or "Exchange unavailable"}
        </div>
        """,
        unsafe_allow_html=True,
    )

with date_col:
    st.markdown(
        f"""
        <div style="text-align:right;padding-top:10px">
            <div class="eyebrow">REPORT DATE</div>
            <div style="color:#E4D9C1;font-size:0.88rem;margin-top:6px">
                {datetime.now().strftime("%d %B %Y")}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==========================================================
# PROVIDER STATUS
# ==========================================================

if price_error:
    st.warning(f"Stock data: {price_error}")

if news_error:
    st.warning(f"News provider: {news_error}")
if benchmark_error:
    st.warning(f"Benchmark data: {benchmark_error}")


# ==========================================================
# KEY METRICS
# ==========================================================

st.markdown('<div class="gold-line"></div>', unsafe_allow_html=True)

latest_price = prices.iloc[-1] if not prices.empty else None

latest_date = (
    display_date(latest_price["Date"])
    if latest_price is not None
    else "Unavailable"
)

latest_close = (
    latest_price["Close"]
    if latest_price is not None
    else None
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

metrics = st.columns(5)

metrics[0].metric("LATEST CLOSE", format_price(latest_close, currency))

metrics[1].metric(
    "DAILY CHANGE",
    f"{change:+.2f}%" if change is not None and pd.notna(change) else "—",
)

metrics[2].metric("NEWS HEADLINES", f"{len(scored):,}")

metrics[3].metric(
    "AVG. SENTIMENT",
    f"{average_sentiment:+.3f}"
    if average_sentiment is not None and pd.notna(average_sentiment)
    else "—",
)

metrics[4].metric("LATEST PRICE DATE", latest_date)


# ==========================================================
# PRICE AND SENTIMENT CHARTS
# ==========================================================

st.markdown('<div class="gold-line"></div>', unsafe_allow_html=True)

left, right = st.columns([1.35, 1], gap="large")

with left:
    st.markdown('<div class="eyebrow">01 / MARKET PERFORMANCE</div>', unsafe_allow_html=True)
    st.subheader("Price evolution")

    if not prices.empty:
        price_chart = go.Figure()

        price_chart.add_trace(
            go.Scatter(
                x=prices["Date"],
                y=prices["Close"],
                mode="lines",
                name="Closing price",
                line=dict(color="#D9BD7C", width=2.5),
                fill="tozeroy",
                fillcolor="rgba(214,184,120,0.07)",
                hovertemplate=(
                    "%{x|%d %b %Y}<br>"
                    + currency_symbol(currency)
                    + "%{y:,.2f}<extra></extra>"
                ),
            )
        )

        make_chart_layout(price_chart, 355)

        price_chart.update_layout(
            yaxis_title=f"Price ({currency or 'local currency'})",
            showlegend=False,
        )

        st.plotly_chart(
            price_chart,
            use_container_width=True,
            config={"displayModeBar": False, "scrollZoom": False},
        )

        if "Volume" in prices.columns:
            volume_chart = go.Figure()

            volume_chart.add_trace(
                go.Bar(
                    x=prices["Date"],
                    y=prices["Volume"],
                    marker_color="rgba(191,157,95,0.55)",
                    name="Volume",
                )
            )

            make_chart_layout(volume_chart, 190)
            volume_chart.update_layout(title="Trading volume")

            st.plotly_chart(
                volume_chart,
                use_container_width=True,
                config={"displayModeBar": False},
            )

    else:
        st.info("Price data is unavailable for this ticker.")


with right:
    st.markdown('<div class="eyebrow">02 / SENTIMENT INTELLIGENCE</div>', unsafe_allow_html=True)
    st.subheader("News sentiment trend")

    if not daily.empty:
        sentiment_chart = go.Figure()

        sentiment_chart.add_trace(
            go.Scatter(
                x=daily["date"],
                y=daily["daily_sentiment"],
                mode="lines+markers",
                line=dict(color="#E1C78C", width=2.5),
                marker=dict(
                    size=7,
                    color="#E1C78C",
                    line=dict(color="#111317", width=1.5),
                ),
                fill="tozeroy",
                fillcolor="rgba(214,184,120,0.06)",
                name="Daily sentiment",
            )
        )

        sentiment_chart.add_hline(
            y=0,
            line_dash="dot",
            line_color="rgba(220,220,220,0.35)",
        )

        make_chart_layout(sentiment_chart, 310)

        sentiment_chart.update_layout(
            yaxis_title="VADER score",
            showlegend=False,
        )

        st.plotly_chart(
            sentiment_chart,
            use_container_width=True,
            config={"displayModeBar": False},
        )

    else:
        st.info("No sentiment observations in the selected period.")

    if not scored.empty:
        counts = (
            scored["sentiment"]
            .value_counts()
            .reindex(["Positive", "Neutral", "Negative"], fill_value=0)
        )

        sentiment_colors = {
            "Positive": "#BCA16B",
            "Neutral": "#858B96",
            "Negative": "#A76B68",
        }

        distribution = go.Figure(
            go.Bar(
                x=counts.index,
                y=counts.values,
                marker_color=[
                    sentiment_colors[label] for label in counts.index
                ],
            )
        )

        make_chart_layout(distribution, 180)
        distribution.update_layout(
            title="Headline distribution",
            showlegend=False,
        )

        st.plotly_chart(
            distribution,
            use_container_width=True,
            config={"displayModeBar": False},
        )


# ==========================================================
# FINANCIAL NEWS
# ==========================================================

st.markdown('<div class="gold-line"></div>', unsafe_allow_html=True)

st.markdown('<div class="eyebrow">03 / NEWS INTELLIGENCE</div>', unsafe_allow_html=True)
st.subheader("Financial news")

st.caption(
    f"News coverage for {company_name}. "
    "Headlines are retrieved through Google News RSS."
)

filter_value = st.radio(
    "Sentiment filter",
    ["All", "Positive", "Neutral", "Negative"],
    horizontal=True,
)

visible = (
    scored
    if filter_value == "All"
    else scored[scored["sentiment"] == filter_value]
)

if visible.empty:
    st.info("No headlines match this filter or ticker.")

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
        pd.to_datetime(table["published_at"], utc=True, errors="coerce")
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
            "source": st.column_config.TextColumn("Publisher"),
            "published_at": st.column_config.TextColumn("Published"),
            "sentiment": st.column_config.TextColumn("Sentiment"),
            "compound": st.column_config.NumberColumn(
                "VADER score",
                format="%+.3f",
            ),
            "url": st.column_config.LinkColumn(
                "Read article",
                display_text="Open",
            ),
        },
    )


# ==========================================================
# SENTIMENT VS RETURNS
# ==========================================================

st.markdown('<div class="gold-line"></div>', unsafe_allow_html=True)

st.markdown('<div class="eyebrow">04 / QUANTITATIVE ANALYSIS</div>', unsafe_allow_html=True)
st.subheader("Sentiment versus next-trading-day returns")

st.caption(
    "Exploratory comparison of daily news sentiment and the subsequent "
    "available trading session's close-to-close return."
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
        color_discrete_sequence=["#D8BC7E"],
        template="plotly_dark",
    )

    make_chart_layout(scatter, 370)

    scatter.update_layout(
        xaxis_title="Daily VADER sentiment",
        yaxis_title="Next trading-day return (%)",
        showlegend=False,
    )

    st.plotly_chart(
        scatter,
        use_container_width=True,
        config={"displayModeBar": False},
    )

else:
    st.info("Not enough matched observations for this analysis.")


# ==========================================================
# CORRELATION METRICS
# ==========================================================

correlation_columns = st.columns(4)

correlation_columns[0].metric(
    "OBSERVATIONS",
    stats["n"],
)

correlation_columns[1].metric(
    "PEARSON r",
    f"{stats['pearson']:.3f}"
    if stats["pearson"] is not None
    else "Need 3+",
)

correlation_columns[2].metric(
    "SPEARMAN ρ",
    f"{stats['spearman']:.3f}"
    if stats["spearman"] is not None
    else "Need 3+",
)

correlation_columns[3].metric(
    "P-VALUE",
    f"{stats['pearson_p']:.3f}"
    if stats["pearson_p"] is not None
    else "Unavailable",
)

st.info(plain_english(stats))

st.markdown('<div class="gold-line"></div>', unsafe_allow_html=True)
st.markdown('<div class="eyebrow">05 / HISTORICAL RISK & COVERAGE</div>', unsafe_allow_html=True)
risk_cols = st.columns(3)
risk_cols[0].metric("ANNUALISED VOLATILITY", f"{risk['volatility']:.1f}%" if risk['volatility'] is not None else "—")
risk_cols[1].metric("MAXIMUM DRAWDOWN", f"{risk['max_drawdown']:.1f}%" if risk['max_drawdown'] is not None else "—")
risk_cols[2].metric("MATCHED DAILY OBSERVATIONS", len(matched))
if not rolling.empty and rolling['rolling_pearson'].notna().any():
    rolling_chart = px.line(rolling, x="date", y="rolling_pearson", template="plotly_dark", color_discrete_sequence=["#C9A968"])
    make_chart_layout(rolling_chart, 270)
    rolling_chart.add_hline(y=0, line_dash="dot", line_color="#77736A")
    rolling_chart.update_layout(title="30-observation rolling sentiment / return correlation", yaxis_title="Pearson r")
    st.plotly_chart(rolling_chart, use_container_width=True, config={"displayModeBar": False})
st.caption(f"Historical price coverage: {display_date(prices['Date'].min()) if not prices.empty else 'Unavailable'} to {display_date(prices['Date'].max()) if not prices.empty else 'Unavailable'}. News is collected from Google News RSS and stored locally; RSS search results are not an exhaustive historical archive.")

coverage = news_coverage(ticker)
st.markdown('<div class="eyebrow">RSS NEWS COVERAGE</div>', unsafe_allow_html=True)
coverage_cols = st.columns(3)
coverage_cols[0].metric("STORED ARTICLES", coverage["total"])
coverage_cols[1].metric("EARLIEST COLLECTED", display_date(coverage["earliest"]) if coverage["earliest"] else "—")
coverage_cols[2].metric("LATEST COLLECTED", display_date(coverage["latest"]) if coverage["latest"] else "—")
if coverage["by_year"]:
    yearly = pd.DataFrame({"year": list(coverage["by_year"].keys()), "articles": list(coverage["by_year"].values())})
    coverage_chart = px.bar(yearly, x="year", y="articles", template="plotly_dark", color_discrete_sequence=["#8E7550"])
    make_chart_layout(coverage_chart, 220); coverage_chart.update_layout(title="Collected articles by calendar year")
    st.plotly_chart(coverage_chart, use_container_width=True, config={"displayModeBar": False})
st.caption(f"Requested research period: {period_label}. Actual RSS coverage: {display_date(coverage['earliest']) if coverage['earliest'] else 'no collected articles'} to {display_date(coverage['latest']) if coverage['latest'] else 'no collected articles'}. Google News RSS does not guarantee complete historical coverage.")


st.markdown('<div class="gold-line"></div>', unsafe_allow_html=True)
st.markdown(
    '<div class="eyebrow">06 / BENCHMARK ANALYSIS</div>',
    unsafe_allow_html=True
)
st.subheader("Company vs Market Benchmark")

st.caption(
    f"Benchmark: {benchmark_name}. "
    "Both series are rebased to 100 at the beginning of the "
    "common observation period."
)

if not benchmark_returns.empty:
    comparison = benchmark_returns.copy()

    comparison["Company Performance"] = (
        100 * (
            1 + comparison["stock_return_pct"] / 100
        )
    )

    comparison["Benchmark Performance"] = (
        100 * (
            1 + comparison["benchmark_return_pct"] / 100
        )
    )

    comparison["Company Performance"] = (
        comparison["Company Performance"].cumprod()
    )

    comparison["Benchmark Performance"] = (
        comparison["Benchmark Performance"].cumprod()
    )

    comparison_chart = go.Figure()

    comparison_chart.add_trace(
        go.Scatter(
            x=comparison["Date"],
            y=comparison["Company Performance"],
            name=ticker,
            mode="lines",
            line=dict(color="#D6B878", width=2.5),
        )
    )

    comparison_chart.add_trace(
        go.Scatter(
            x=comparison["Date"],
            y=comparison["Benchmark Performance"],
            name=benchmark_name,
            mode="lines",
            line=dict(color="#8BA8D8", width=2),
        )
    )

    make_chart_layout(comparison_chart, 340)

    comparison_chart.update_layout(
        yaxis_title="Indexed performance (Base = 100)",
        legend=dict(
            orientation="h",
            y=1.12,
            x=0,
        ),
        hovermode="x unified",
    )

    st.plotly_chart(
        comparison_chart,
        use_container_width=True,
        config={"displayModeBar": False},
    )

    st.markdown("**Cumulative Abnormal Return (CAR)**")

    car_chart = go.Figure()

    car_chart.add_trace(
        go.Scatter(
            x=benchmark_returns["Date"],
            y=benchmark_returns["cumulative_abnormal_return_pct"],
            name="CAR",
            line=dict(color="#D6B878", width=2),
            fill="tozeroy",
            fillcolor="rgba(214,184,120,0.07)",
        )
    )

    make_chart_layout(car_chart, 260)
    car_chart.update_layout(yaxis_title="CAR (%)")

    st.plotly_chart(
        car_chart,
        use_container_width=True,
        config={"displayModeBar": False},
    )

    company_return = (
        comparison["Company Performance"].iloc[-1] - 100
    )

    benchmark_return = (
        comparison["Benchmark Performance"].iloc[-1] - 100
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("COMPANY RETURN", f"{company_return:+.2f}%")
    col2.metric("BENCHMARK RETURN", f"{benchmark_return:+.2f}%")
    col3.metric(
        "EXCESS RETURN",
        f"{company_return - benchmark_return:+.2f}%"
    )

else:
    st.info(
        "Benchmark comparison is unavailable for the selected data range."
    )

st.caption(f"Benchmark: {benchmark_name}. Abnormal return = stock daily return − benchmark daily return; this is a simple benchmark-adjusted measure, not an asset-pricing model.")
if not benchmark_returns.empty:
    benchmark_chart=go.Figure()
    benchmark_chart.add_trace(go.Scatter(x=benchmark_returns.Date,y=benchmark_returns.cumulative_abnormal_return_pct,name="Cumulative abnormal return",line=dict(color="#D6B878",width=2)))
    make_chart_layout(benchmark_chart,260); benchmark_chart.update_layout(yaxis_title="CAR (%)",showlegend=False)
    st.plotly_chart(benchmark_chart,use_container_width=True,config={"displayModeBar":False})
else:
    st.info("Benchmark comparison is unavailable for the selected data range.")


# ==========================================================
# METHODOLOGY
# ==========================================================

st.markdown('<div class="gold-line"></div>', unsafe_allow_html=True)

with st.expander("Research methodology and limitations"):
    st.markdown(
        """
        **Data sources**
        - Stock prices: Yahoo Finance through yfinance.
        - Financial news: Google News RSS.
        - Sentiment model: VADER.

        **Analytical methodology**
        - Headlines are assigned compound sentiment scores.
        - Headline scores are aggregated into daily sentiment.
        - Daily sentiment is matched with the next available trading
          session's close-to-close stock return.
        - Pearson and Spearman correlations are calculated on matched
          observations.

        **Limitations**
        - Google News may return incomplete or unrelated headlines.
        - VADER is a general English-language sentiment model, not a
          finance-specific model.
        - Sentiment does not necessarily predict market returns.
        - Correlation does not establish causation.
        - Prices may be delayed.
        - Market movements are influenced by many factors beyond news.
        """
    )

st.markdown(
    """
    <div style="
        text-align:center;
        padding:25px 0 5px 0;
        color:#77736A;
        font-size:0.7rem;
        letter-spacing:2px;
    ">
        ◈ MARKETPULSE AI &nbsp; · &nbsp; OBSIDIAN EDITION
        <br><br>
        FINANCIAL INTELLIGENCE FOR RESEARCH AND DISCOVERY
    </div>
    """,
    unsafe_allow_html=True,
)
