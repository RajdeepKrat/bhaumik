import os
import datetime as dt
import requests

import yfinance as yf
import plotly.graph_objects as go
import streamlit as st

# -----------------------------
# CONFIG
# -----------------------------
st.set_page_config(
    page_title="India Finance Dashboard",
    page_icon="📈",
    layout="wide"
)

st.title("📊 India Financial Dashboard")
st.caption("Live indices, charts, FX & news — powered by yfinance + News API")

# -----------------------------
# HELPERS & CONSTANTS
# -----------------------------

# Yahoo Finance index symbols
INDICES = {
    "Nifty 50": "^NSEI",
    "Sensex": "^BSESN",
    "Bank Nifty": "^NSEBANK",
    "Nifty IT": "^CNXIT",
}

FX_TICKERS = {
    "USD/INR": "USDINR=X",
    "EUR/INR": "EURINR=X",
    "GBP/INR": "GBPINR=X",
}

COMMODITIES = {
    "Gold (MCX proxy - GOLDBEES)": "GOLDBEES.NS",
    "Crude Oil (Brent proxy)": "BZ=F",
}

NEWS_API_KEY = st.secrets.get("NEWS_API_KEY", None)  # set in Streamlit secrets


@st.cache_data(ttl=600)
def get_history(ticker, start, end):
    """Fetch historical prices from yfinance."""
    df = yf.download(ticker, start=start, end=end)
    if df.empty:
        return None
    return df


@st.cache_data(ttl=300)
def get_quote(ticker):
    """Fetch latest info for a ticker."""
    ticker_obj = yf.Ticker(ticker)
    info = ticker_obj.history(period="1d")
    if info.empty:
        return None
    last_row = info.iloc[-1]
    return {
        "last_price": float(last_row["Close"]),
        "open": float(last_row["Open"]),
        "high": float(last_row["High"]),
        "low": float(last_row["Low"]),
    }


@st.cache_data(ttl=600)
def fetch_news():
    """Get India business/market news using NewsAPI (needs API key)."""
    if not NEWS_API_KEY:
        return None

    url = (
        "https://newsapi.org/v2/top-headlines?"
        "country=in&category=business&pageSize=10&apiKey=" + NEWS_API_KEY
    )
    try:
        resp = requests.get(url, timeout=10)
        data = resp.json()
        if data.get("status") != "ok":
            return None
        return data.get("articles", [])
    except Exception:
        return None


def plot_price_chart(df, title):
    """Create a Plotly line chart for Close price."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df.index,
            y=df["Close"],
            mode="lines",
            name="Close",
        )
    )
    fig.update_layout(
        title=title,
        xaxis_title="Date",
        yaxis_title="Price",
        margin=dict(l=10, r=10, t=40, b=10),
        height=300,
    )
    return fig


# -----------------------------
# SIDEBAR – CONTROLS
# -----------------------------

st.sidebar.header("⚙️ Controls")

default_start = dt.date(2021, 1, 1)
start_date = st.sidebar.date_input("Start Date", value=default_start)
end_date = st.sidebar.date_input("End Date", value=dt.date.today())

if start_date >= end_date:
    st.sidebar.error("Start date must be before end date.")

chosen_indices = st.sidebar.multiselect(
    "Select indices to chart",
    list(INDICES.keys()),
    default=["Nifty 50", "Sensex", "Bank Nifty"]
)

show_fx = st.sidebar.checkbox("Show FX Rates (INR pairs)", value=True)
show_comm = st.sidebar.checkbox("Show Commodities", value=True)
show_news = st.sidebar.checkbox("Show Market News", value=True)

st.sidebar.markdown("---")
st.sidebar.caption("Data source: Yahoo Finance & NewsAPI")


# -----------------------------
# TOP SECTION – KPIs (INDICES)
# -----------------------------

st.subheader("📈 Indian Market Indices – Live Snapshot")

kpi_cols = st.columns(len(chosen_indices) if chosen_indices else 1)

if not chosen_indices:
    st.info("Select at least one index from the sidebar to see KPIs.")
else:
    for col, name in zip(kpi_cols, chosen_indices):
        ticker = INDICES[name]
        quote = get_quote(ticker)
        with col:
            st.markdown(f"**{name}**")
            if quote:
                last_price = quote["last_price"]
                change = quote["last_price"] - quote["open"]
                pct_change = (change / quote["open"]) * 100 if quote["open"] else 0
                arrow = "🔺" if change >= 0 else "🔻"
                st.metric(
                    label="Last Price",
                    value=f"{last_price:,.2f}",
                    delta=f"{arrow} {change:,.2f} ({pct_change:,.2f}%)",
                )
            else:
                st.write("_No data_")

# -----------------------------
# MIDDLE SECTION – INDEX CHARTS
# -----------------------------
st.markdown("---")
st.subheader("📉 Index Charts (Jan 2021 – Today or custom)")

if start_date < end_date and chosen_indices:
    for name in chosen_indices:
        ticker = INDICES[name]
        df = get_history(ticker, start_date, end_date)
        if df is not None:
            fig = plot_price_chart(df, f"{name} – Close Price")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning(f"No data for {name} in selected period.")
else:
    st.info("Adjust date range or indices selection to see charts.")

# -----------------------------
# FX & COMMODITIES SECTION
# -----------------------------
st.markdown("---")
cols_fx_comm = st.columns(2)

with cols_fx_comm[0]:
    if show_fx:
        st.subheader("💱 Key FX Rates (vs INR)")
        for pair_name, symbol in FX_TICKERS.items():
            quote = get_quote(symbol)
            if quote:
                st.write(
                    f"**{pair_name}**: {quote['last_price']:.3f} "
                    f"(High: {quote['high']:.3f}, Low: {quote['low']:.3f})"
                )
            else:
                st.write(f"**{pair_name}**: _No data_")
    else:
        st.subheader("💱 FX Rates")
        st.caption("Enable in sidebar to view FX rates.")

with cols_fx_comm[1]:
    if show_comm:
        st.subheader("🛢️ Commodities Snapshot")
        for comm_name, symbol in COMMODITIES.items():
            quote = get_quote(symbol)
            if quote:
                st.write(
                    f"**{comm_name}**: {quote['last_price']:.2f} "
                    f"(High: {quote['high']:.2f}, Low: {quote['low']:.2f})"
                )
            else:
                st.write(f"**{comm_name}**: _No data_")
    else:
        st.subheader("🛢️ Commodities")
        st.caption("Enable in sidebar to view commodities.")

# -----------------------------
# NEWS SECTION
# -----------------------------
st.markdown("---")
st.subheader("📰 India Market & Business News")

if show_news:
    if NEWS_API_KEY is None:
        st.warning(
            "No NEWS_API_KEY found in Streamlit secrets. "
            "Add one from newsapi.org to enable live news."
        )
    else:
        articles = fetch_news()
        if not articles:
            st.info("No news available right now or API limit reached.")
        else:
            for art in articles:
                st.markdown(f"**[{art.get('title')}]({art.get('url')})**")
                if art.get("source", {}).get("name"):
                    st.caption(f"Source: {art['source']['name']}")
                if art.get("description"):
                    st.write(art["description"])
                st.markdown("---")
else:
    st.caption("Enable 'Show Market News' in the sidebar to view latest headlines.")
