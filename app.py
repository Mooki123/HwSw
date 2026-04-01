"""
app.py
------
Streamlit web application for Financial Sentiment Analysis.

Two main sections:
  1. Live Headline Analyser  — type any headline, get instant TextBlob result
  2. Historical Timeline     — select a ticker + date range, pull from MongoDB
                               and display a sentiment trend chart

Run with:
    streamlit run app.py
"""

import os
import logging
from datetime import date, timedelta

import pandas as pd
import streamlit as st
from pymongo import MongoClient

from nlp_utils import get_sentiment, get_sentiment_score

# ── Logging setup ─────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("streamlit_app")
log.info("📈 Financial Sentiment Analyser — Streamlit app starting")

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Financial Sentiment Analyser",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── MongoDB config ────────────────────────────────────────────────────────────
MONGO_URI = os.getenv("MONGO_URI", "mongodb://admin:password123@localhost:27017/")
MONGO_DB = os.getenv("MONGO_DB", "sentiment_db")
MONGO_COLLECTION = os.getenv("MONGO_COLLECTION", "sentiment_aggregates")

SENTIMENT_COLORS = {
    "Positive": "#22c55e",   # green
    "Negative": "#ef4444",   # red
    "Neutral":  "#eab308",   # amber
}

SENTIMENT_EMOJI = {
    "Positive": "🟢",
    "Negative": "🔴",
    "Neutral":  "🟡",
}

AVAILABLE_TICKERS = [
    "RELIANCE.NS",
    "TCS.NS",
    "INFY.NS",
    "HDFCBANK.NS",
    "WIPRO.NS",
]


# ── MongoDB helpers ───────────────────────────────────────────────────────────
@st.cache_resource(show_spinner=False)
def get_mongo_client():
    """Return a cached MongoDB client (one connection per app session)."""
    try:
        log.info("Attempting MongoDB connection at %s", MONGO_URI.split('@')[-1])
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
        client.admin.command("ping")
        log.info("✅ MongoDB connection established successfully")
        return client
    except Exception as exc:
        log.error("❌ MongoDB connection failed: %s", exc)
        return None


def fetch_timeline(ticker: str, start_date: date, end_date: date) -> pd.DataFrame:
    """
    Pull aggregated sentiment counts from MongoDB for a given ticker
    between start_date and end_date.

    Returns a DataFrame with columns: date, sentiment, count.
    """
    log.info("Fetching timeline for %s from %s to %s", ticker, start_date, end_date)
    client = get_mongo_client()
    if client is None:
        log.warning("Cannot fetch timeline — MongoDB client is None")
        return pd.DataFrame()

    collection = client[MONGO_DB][MONGO_COLLECTION]
    cursor = collection.find(
        {
            "ticker": ticker,
            "date": {
                "$gte": str(start_date),
                "$lte": str(end_date),
            },
        },
        {"_id": 0, "date": 1, "sentiment": 1, "count": 1},
    ).sort("date", 1)

    docs = list(cursor)
    if not docs:
        log.info("No records found for %s in date range", ticker)
        return pd.DataFrame()

    df = pd.DataFrame(docs)
    df["date"] = pd.to_datetime(df["date"])
    log.info("Fetched %d records for %s", len(df), ticker)
    return df


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.image(
        "https://upload.wikimedia.org/wikipedia/commons/thumb/1/1b/NSE_Logo.svg/320px-NSE_Logo.svg.png",
        width=180,
    )
    st.markdown("## ⚙️ Settings")

    mongo_status = get_mongo_client()
    if mongo_status:
        st.success("✅ MongoDB Connected")
    else:
        st.error("❌ MongoDB Offline\n\nRun `docker-compose up -d` to start it.")

    st.markdown("---")
    st.markdown(
        """
        **How it works:**
        - 🧠 *Live Analysis* uses TextBlob NLP locally
        - 📊 *Historical Timeline* queries MongoDB (populated by the Spark pipeline)
        - Run `python spark_sentiment_pipeline.py` to populate the DB
        """
    )
    st.markdown("---")
    st.caption("Built with PySpark · TextBlob · MongoDB · Streamlit")


# ── Main UI ───────────────────────────────────────────────────────────────────
st.title("📈 Financial Sentiment Analyser")
st.markdown(
    "Analyse news headlines in real-time or explore historical sentiment trends "
    "powered by a PySpark pipeline and MongoDB."
)
st.markdown("---")

tab1, tab2 = st.tabs(["🧠 Live Headline Analyser", "📊 Historical Timeline"])


# ──────────────────────────────────────────────────────────────────────────────
# TAB 1 — Live Headline Analyser
# ──────────────────────────────────────────────────────────────────────────────
with tab1:
    st.subheader("🧠 Analyse a Fresh Headline")
    st.markdown(
        "Type any financial news headline below and click **Analyse** "
        "to get an instant sentiment reading."
    )

    col_input, col_example = st.columns([3, 1])

    with col_input:
        headline_input = st.text_area(
            label="Headline",
            placeholder="e.g. Reliance faces supply chain disruptions due to port congestion...",
            height=100,
            label_visibility="collapsed",
        )

    with col_example:
        st.markdown("**Try an example:**")
        if st.button("📈 Bullish headline"):
            headline_input = "Reliance Industries reports record quarterly profit beating all estimates"
        if st.button("📉 Bearish headline"):
            headline_input = "TCS faces headwinds in North America due to severe budget cuts"
        if st.button("📰 Neutral headline"):
            headline_input = "Infosys announces strategic leadership succession plan"

    analyse_btn = st.button("🔍 Analyse Sentiment", type="primary", use_container_width=True)

    if analyse_btn or (headline_input and len(headline_input.strip()) > 5):
        if headline_input and len(headline_input.strip()) > 0:
            log.info("Live analysis requested for headline: '%.60s...'" , headline_input)
            result = get_sentiment_score(headline_input)
            sentiment = result["sentiment"]
            polarity = result["polarity"]
            subjectivity = result["subjectivity"]
            emoji = SENTIMENT_EMOJI[sentiment]
            color = SENTIMENT_COLORS[sentiment]
            log.info("Analysis result — Sentiment=%s, Polarity=%.4f", sentiment, polarity)

            st.markdown("---")
            st.markdown("### Result")

            c1, c2, c3 = st.columns(3)
            c1.metric(
                label="Sentiment",
                value=f"{emoji} {sentiment}",
            )
            c2.metric(
                label="Polarity Score",
                value=f"{polarity:+.4f}",
                help="Range: -1.0 (most negative) to +1.0 (most positive). "
                     "Neutral band: [-0.05, +0.05]",
            )
            c3.metric(
                label="Subjectivity",
                value=f"{subjectivity:.4f}",
                help="0 = fully objective, 1 = highly subjective opinion",
            )

            # Polarity bar visual
            st.markdown("**Polarity Spectrum**")
            # Normalize polarity from [-1, 1] to [0, 100]
            normalized = int((polarity + 1) / 2 * 100)
            bar_color = color
            st.markdown(
                f"""
                <div style="background:#1e1e2e; border-radius:8px; padding:4px; height:24px; width:100%;">
                  <div style="background:{bar_color}; border-radius:6px; height:16px;
                              width:{normalized}%; margin-top:0px; transition:width 0.4s;">
                  </div>
                </div>
                <p style="font-size:11px; color:#888; margin-top:4px;">
                  &nbsp;&nbsp;← Negative &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;
                  Neutral &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; Positive →
                </p>
                """,
                unsafe_allow_html=True,
            )

            # Insight card
            st.markdown("---")
            if sentiment == "Positive":
                st.info(
                    f"💡 This headline carries a **positive** tone — "
                    f"typically associated with bullish market signals for the mentioned stock."
                )
            elif sentiment == "Negative":
                st.warning(
                    f"💡 This headline carries a **negative** tone — "
                    f"often correlated with bearish price pressure or investor concern."
                )
            else:
                st.info(
                    f"💡 This headline is relatively **neutral** — "
                    f"factual reporting with limited directional sentiment bias."
                )
        else:
            st.warning("Please enter a headline to analyse.")


# ──────────────────────────────────────────────────────────────────────────────
# TAB 2 — Historical Timeline
# ──────────────────────────────────────────────────────────────────────────────
with tab2:
    st.subheader("📊 Historical Sentiment Timeline")
    st.markdown(
        "Select a stock ticker and date range to visualise aggregated sentiment "
        "trends processed by the PySpark pipeline."
    )

    col_ticker, col_dates = st.columns([1, 2])

    with col_ticker:
        selected_ticker = st.selectbox(
            "Select Ticker",
            options=AVAILABLE_TICKERS,
            index=0,
        )

    with col_dates:
        date_range = st.date_input(
            "Date Range",
            value=(date(2026, 3, 1), date(2026, 3, 10)),
            min_value=date(2025, 1, 1),
            max_value=date.today(),
        )

    if st.button("📥 Load Timeline", type="primary", use_container_width=True):
        if len(date_range) != 2:
            st.warning("Please select a valid date range (start and end).")
        else:
            start_d, end_d = date_range

            with st.spinner(f"Fetching {selected_ticker} sentiment data from MongoDB..."):
                df = fetch_timeline(selected_ticker, start_d, end_d)

            if df.empty:
                st.error(
                    "No data found. Make sure you have:\n"
                    "1. Docker running: `docker-compose up -d`\n"
                    "2. Run the pipeline: `python spark_sentiment_pipeline.py`"
                )
            else:
                st.success(f"✅ Found {len(df)} records for **{selected_ticker}**")

                # Pivot: one column per sentiment category
                pivot = (
                    df.pivot_table(
                        index="date",
                        columns="sentiment",
                        values="count",
                        aggfunc="sum",
                        fill_value=0,
                    )
                    .reset_index()
                )
                pivot = pivot.set_index("date")

                # Ensure all three sentiment columns exist
                for s in ["Positive", "Negative", "Neutral"]:
                    if s not in pivot.columns:
                        pivot[s] = 0

                pivot = pivot[["Positive", "Neutral", "Negative"]]

                st.markdown("---")
                st.markdown(f"### {selected_ticker} — Sentiment Over Time")

                # Line chart
                st.line_chart(
                    pivot,
                    color=["#22c55e", "#eab308", "#ef4444"],
                    height=350,
                )

                # Summary metrics
                total = df["count"].sum()
                pos_total = int(df.loc[df["sentiment"] == "Positive", "count"].sum())
                neg_total = int(df.loc[df["sentiment"] == "Negative", "count"].sum())
                neu_total = int(df.loc[df["sentiment"] == "Neutral", "count"].sum())

                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Total Headlines", total)
                m2.metric("🟢 Positive", pos_total, f"{pos_total/total*100:.0f}%")
                m3.metric("🔴 Negative", neg_total, f"{neg_total/total*100:.0f}%")
                m4.metric("🟡 Neutral", neu_total, f"{neu_total/total*100:.0f}%")

                # Raw data expander
                with st.expander("🗃️ View Raw Data from MongoDB"):
                    st.dataframe(
                        df.rename(columns={"date": "Date", "sentiment": "Sentiment", "count": "Count"}),
                        use_container_width=True,
                    )

                    csv_export = df.to_csv(index=False)
                    st.download_button(
                        label="⬇️ Download as CSV",
                        data=csv_export,
                        file_name=f"{selected_ticker}_sentiment_{start_d}_{end_d}.csv",
                        mime="text/csv",
                    )
