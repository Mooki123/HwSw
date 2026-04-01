"""
nlp_utils.py
------------
Sentiment analysis utility module.

Provides get_sentiment(text) which returns "Positive", "Negative", or "Neutral"
using TextBlob polarity scores.

This module is intentionally standalone so it can be:
  - Imported directly into the Streamlit app (app.py)
  - Registered as a PySpark UDF inside spark_sentiment_pipeline.py
"""

import logging

from textblob import TextBlob

# ── Logging setup ─────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("nlp_utils")


# ── Thresholds ────────────────────────────────────────────────────────────────
# TextBlob polarity ranges from -1.0 (most negative) to +1.0 (most positive).
# Values inside [-THRESHOLD, +THRESHOLD] are considered Neutral.
POSITIVE_THRESHOLD = 0.05
NEGATIVE_THRESHOLD = -0.05


def get_sentiment(text: str) -> str:
    """
    Analyse the sentiment of a given text string.

    Parameters
    ----------
    text : str
        A news headline or any short piece of financial text.

    Returns
    -------
    str
        One of: "Positive", "Negative", "Neutral"

    Examples
    --------
    >>> get_sentiment("Reliance reports record profits beating all estimates")
    'Positive'
    >>> get_sentiment("Infosys faces major regulatory headwinds")
    'Negative'
    >>> get_sentiment("TCS announces leadership transition")
    'Neutral'
    """
    if not text or not isinstance(text, str):
        log.warning("get_sentiment called with invalid input: %s", type(text).__name__)
        return "Neutral"

    text = text.strip()
    if len(text) == 0:
        log.warning("get_sentiment called with empty string")
        return "Neutral"

    polarity = TextBlob(text).sentiment.polarity

    if polarity > POSITIVE_THRESHOLD:
        label = "Positive"
    elif polarity < NEGATIVE_THRESHOLD:
        label = "Negative"
    else:
        label = "Neutral"

    log.debug("Sentiment: %s (polarity=%.4f) for '%.50s'", label, polarity, text)
    return label


def get_sentiment_score(text: str) -> dict:
    """
    Return full sentiment details including polarity and subjectivity.

    Parameters
    ----------
    text : str
        A news headline or short text.

    Returns
    -------
    dict with keys: sentiment (str), polarity (float), subjectivity (float)
    """
    if not text or not isinstance(text, str):
        log.warning("get_sentiment_score called with invalid input: %s", type(text).__name__)
        return {"sentiment": "Neutral", "polarity": 0.0, "subjectivity": 0.0}

    blob = TextBlob(text.strip())
    polarity = blob.sentiment.polarity
    subjectivity = blob.sentiment.subjectivity

    if polarity > POSITIVE_THRESHOLD:
        label = "Positive"
    elif polarity < NEGATIVE_THRESHOLD:
        label = "Negative"
    else:
        label = "Neutral"

    return {
        "sentiment": label,
        "polarity": round(polarity, 4),
        "subjectivity": round(subjectivity, 4),
    }


# ── Quick self-test ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    test_headlines = [
        "Reliance Industries reports record quarterly profit beating all estimates",
        "TCS faces headwinds in North America market due to client budget cuts",
        "Infosys announces strategic leadership transition",
        "HDFC Bank loan growth remains resilient despite tight liquidity environment",
        "Wipro faces persistent demand uncertainty and client budget pressure",
    ]

    print("\n🔍 NLP Utils — Self Test\n" + "─" * 50)
    for headline in test_headlines:
        result = get_sentiment_score(headline)
        emoji = {"Positive": "🟢", "Negative": "🔴", "Neutral": "🟡"}[result["sentiment"]]
        print(f"{emoji} [{result['sentiment']:8s}] polarity={result['polarity']:+.4f} | {headline[:60]}")
    print("─" * 50)
