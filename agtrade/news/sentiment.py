import logging
from typing import Optional

from agtrade.news.fetcher import NewsArticle

logger = logging.getLogger(__name__)

try:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    _vader = SentimentIntensityAnalyzer()
    HAS_VADER = True
except ImportError:
    HAS_VADER = False
    logger.warning("vaderSentiment not installed. Install: pip install vaderSentiment")


class SentimentAnalyzer:
    def __init__(self):
        self._analyzer = _vader if HAS_VADER else None

    def analyze(self, article: NewsArticle) -> float:
        if self._analyzer is None:
            return 0.0
        text = f"{article.title}. {article.summary}"
        scores = self._analyzer.polarity_scores(text)
        compound = scores["compound"]
        article.sentiment_score = compound
        return compound

    def analyze_batch(self, articles: list[NewsArticle]) -> dict[str, float]:
        symbol_sentiments: dict[str, list[float]] = {}
        for article in articles:
            score = self.analyze(article)
            for sym in article.symbols:
                if sym not in symbol_sentiments:
                    symbol_sentiments[sym] = []
                symbol_sentiments[sym].append(score)

        result = {}
        for sym, scores in symbol_sentiments.items():
            if scores:
                result[sym] = sum(scores) / len(scores)
        return result

    def classify_sentiment(self, score: float) -> str:
        if score >= 0.35:
            return "bullish"
        elif score <= -0.35:
            return "bearish"
        elif score >= 0.1:
            return "slightly_bullish"
        elif score <= -0.1:
            return "slightly_bearish"
        return "neutral"
