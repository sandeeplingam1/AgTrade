from agtrade.news.sentiment import SentimentAnalyzer
from agtrade.news.fetcher import NewsArticle


def test_sentiment_analyzer():
    analyzer = SentimentAnalyzer()
    article = NewsArticle(
        title="Great news for the market",
        summary="Stocks are rallying today with strong gains across all sectors",
        source="test",
        url="https://test.com",
        published_at=None,
        symbols=["SPY"],
    )
    score = analyzer.analyze(article)
    assert isinstance(score, float)
    assert -1 <= score <= 1


def test_sentiment_classify():
    analyzer = SentimentAnalyzer()
    assert analyzer.classify_sentiment(0.5) == "bullish"
    assert analyzer.classify_sentiment(-0.5) == "bearish"
    assert analyzer.classify_sentiment(0.0) == "neutral"
    assert analyzer.classify_sentiment(0.2) == "slightly_bullish"
    assert analyzer.classify_sentiment(-0.2) == "slightly_bearish"


def test_news_article_defaults():
    article = NewsArticle(
        title="Test",
        summary="Test summary",
        source="test",
        url="https://test.com",
        published_at=None,
    )
    assert article.symbols == []
    assert article.sentiment_score is None
