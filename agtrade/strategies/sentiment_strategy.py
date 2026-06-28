import logging
from typing import Any

from agtrade.strategies.base import BaseStrategy
from agtrade.models.market_data import Candle

logger = logging.getLogger(__name__)


class SentimentStrategy(BaseStrategy):
    def __init__(self, params: dict[str, Any] = None):
        params = params or {}
        super().__init__(name="sentiment_strategy", params=params)
        self.sentiment_threshold = float(params.get("sentiment_threshold", 0.35))

    def generate_signal(self, candles: list[Candle]) -> dict[str, Any]:
        return {"action": "hold", "reason": "SentimentStrategy needs external sentiment data"}

    def generate_signal_with_sentiment(
        self, sentiment_score: float, regime: str, direction: str
    ) -> dict[str, Any]:
        action = "hold"
        confidence = abs(sentiment_score)
        reason = ""
        price = 0.0

        if sentiment_score >= self.sentiment_threshold and direction != "downtrend":
            action = "buy"
            reason = f"Bullish sentiment ({sentiment_score:.2f})"
        elif sentiment_score <= -self.sentiment_threshold and direction != "uptrend":
            action = "sell"
            reason = f"Bearish sentiment ({sentiment_score:.2f})"
        else:
            reason = f"Neutral sentiment ({sentiment_score:.2f})"

        if regime in ("volatile", "strong_trend"):
            confidence = min(confidence * 1.2, 1.0)

        return {
            "action": action,
            "reason": reason,
            "confidence": round(confidence, 2),
            "sentiment_score": sentiment_score,
            "price": price,
        }
