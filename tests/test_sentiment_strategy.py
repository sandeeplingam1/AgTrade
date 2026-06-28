from agtrade.strategies.sentiment_strategy import SentimentStrategy


def test_sentiment_strategy_bullish():
    strat = SentimentStrategy(params={"sentiment_threshold": 0.35})
    signal = strat.generate_signal_with_sentiment(0.7, "trending", "uptrend")
    assert signal["action"] == "buy"
    assert signal["confidence"] > 0


def test_sentiment_strategy_bearish():
    strat = SentimentStrategy(params={"sentiment_threshold": 0.35})
    signal = strat.generate_signal_with_sentiment(-0.7, "ranging", "neutral")
    assert signal["action"] == "sell"


def test_sentiment_strategy_neutral():
    strat = SentimentStrategy(params={"sentiment_threshold": 0.35})
    signal = strat.generate_signal_with_sentiment(0.1, "ranging", "neutral")
    assert signal["action"] == "hold"


def test_sentiment_strategy_override_downtrend():
    strat = SentimentStrategy(params={"sentiment_threshold": 0.35})
    signal = strat.generate_signal_with_sentiment(0.5, "ranging", "downtrend")
    assert signal["action"] == "hold"


def test_sentiment_strategy_fallback():
    strat = SentimentStrategy()
    signal = strat.generate_signal([])
    assert signal["action"] == "hold"
