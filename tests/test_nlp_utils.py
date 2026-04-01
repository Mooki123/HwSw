"""
tests/test_nlp_utils.py
-----------------------
Unit tests for the sentiment analysis functions in nlp_utils.py.
Run with:  python -m pytest tests/ -v
"""

import pytest
from nlp_utils import get_sentiment, get_sentiment_score


# ── get_sentiment() tests ─────────────────────────────────────────────────────

class TestGetSentiment:
    """Test the basic sentiment classification function."""

    def test_positive_headline(self):
        text = "Company reports record profits and excellent quarterly results"
        assert get_sentiment(text) == "Positive"

    def test_negative_headline(self):
        text = "Stock crashes after terrible earnings and massive layoffs"
        assert get_sentiment(text) == "Negative"

    def test_neutral_headline(self):
        text = "Company announces leadership transition"
        assert get_sentiment(text) == "Neutral"

    def test_empty_string(self):
        assert get_sentiment("") == "Neutral"

    def test_none_input(self):
        assert get_sentiment(None) == "Neutral"

    def test_whitespace_only(self):
        assert get_sentiment("   ") == "Neutral"

    def test_non_string_input(self):
        assert get_sentiment(12345) == "Neutral"

    def test_returns_valid_label(self):
        """Ensure function always returns one of the three valid labels."""
        headlines = [
            "Great growth and strong demand",
            "Severe losses and declining revenue",
            "Board meeting scheduled for next week",
        ]
        valid = {"Positive", "Negative", "Neutral"}
        for h in headlines:
            assert get_sentiment(h) in valid


# ── get_sentiment_score() tests ───────────────────────────────────────────────

class TestGetSentimentScore:
    """Test the detailed sentiment score function."""

    def test_returns_dict_with_expected_keys(self):
        result = get_sentiment_score("Markets rally on strong earnings")
        assert isinstance(result, dict)
        assert "sentiment" in result
        assert "polarity" in result
        assert "subjectivity" in result

    def test_positive_polarity(self):
        result = get_sentiment_score("Outstanding performance and great results")
        assert result["polarity"] > 0
        assert result["sentiment"] == "Positive"

    def test_negative_polarity(self):
        result = get_sentiment_score("Terrible losses and worst quarter ever")
        assert result["polarity"] < 0
        assert result["sentiment"] == "Negative"

    def test_none_input_returns_neutral(self):
        result = get_sentiment_score(None)
        assert result["sentiment"] == "Neutral"
        assert result["polarity"] == 0.0
        assert result["subjectivity"] == 0.0

    def test_polarity_range(self):
        """Polarity should always be in [-1, 1]."""
        result = get_sentiment_score("Explosive growth in all sectors")
        assert -1.0 <= result["polarity"] <= 1.0

    def test_subjectivity_range(self):
        """Subjectivity should always be in [0, 1]."""
        result = get_sentiment_score("I think this stock is absolutely amazing")
        assert 0.0 <= result["subjectivity"] <= 1.0
