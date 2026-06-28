import logging
from typing import Any

from agtrade.core.agent import BaseAgent
from agtrade.models.market_data import Candle
from agtrade.strategies.base import BaseStrategy
from agtrade.strategies.sentiment_strategy import SentimentStrategy

logger = logging.getLogger(__name__)


class EnsembleSignalAgent(BaseAgent):
    def __init__(self, strategies: list[BaseStrategy], event_bus, config: dict[str, Any] = None):
        super().__init__(name="signal_agent", event_bus=event_bus, config=config)
        self.strategies = strategies
        self._weights: dict[str, float] = {
            s.name: config.get("default_weights", {}).get(s.name, 1.0)
            for s in strategies
        }
        self._sentiment_strategy = None
        for s in strategies:
            if isinstance(s, SentimentStrategy):
                self._sentiment_strategy = s
        self._sentiment: dict[str, float] = {}
        self._regime: dict[str, str] = {}
        self._direction: dict[str, str] = {}
        self._volatility: dict[str, str] = {}
        self._last_signals: dict[str, dict] = {}

    async def on_start(self):
        await super().on_start()
        self.event_bus.subscribe("market_data", self._on_market_data)
        self.event_bus.subscribe("news_sentiment", self._on_news_sentiment)
        self.event_bus.subscribe("regime_update", self._on_regime_update)

    async def on_event(self, event_type: str, **data):
        pass

    async def _on_news_sentiment(self, **data):
        self._sentiment = data.get("sentiment", {})

    async def _on_regime_update(self, **data):
        symbol = data.get("symbol", "")
        self._regime[symbol] = data.get("regime", "ranging")
        self._direction[symbol] = data.get("direction", "neutral")
        self._volatility[symbol] = data.get("volatility", "normal")

    async def _on_market_data(self, **data):
        candles: list[Candle] | None = data.get("candles")
        if not candles:
            return
        symbol = candles[0].symbol
        ticker = data.get("ticker")

        try:
            signal = self._ensemble_decision(symbol, candles)
            self._last_signals[symbol] = signal
            if signal["action"] != "hold":
                logger.info(
                    f"ENSEMBLE [{symbol}]: {signal['action'].upper()} "
                    f"(confidence={signal['confidence']:.2f}, "
                    f"reasons={signal['reasons']})"
                )
            self.emit("signal", symbol=symbol, signal=signal, candles=candles, ticker=ticker)
        except Exception as e:
            logger.error(f"SignalAgent error for {symbol}: {e}")

    def _ensemble_decision(self, symbol: str, candles: list[Candle]) -> dict[str, Any]:
        votes = {"buy": 0.0, "sell": 0.0, "hold": 0.0}
        reasons = []
        confidences = []

        for strategy in self.strategies:
            weight = self._weights.get(strategy.name, 1.0)
            if isinstance(strategy, SentimentStrategy):
                sentiment = self._sentiment.get(symbol, 0.0)
                regime = self._regime.get(symbol, "ranging")
                direction = self._direction.get(symbol, "neutral")
                s = strategy.generate_signal_with_sentiment(sentiment, regime, direction)
            else:
                s = strategy.generate_signal(candles)

            action = s.get("action", "hold")
            confidence = s.get("confidence", 0.5) * weight

            votes[action] = votes.get(action, 0) + confidence
            if action != "hold":
                reasons.append(f"{strategy.name}:{action}({confidence:.2f})")
                confidences.append(confidence)

        if votes["buy"] > votes["sell"] and votes["buy"] > votes["hold"]:
            action = "buy"
            confidence = min(votes["buy"] / max(votes["buy"] + votes["sell"] + votes["hold"], 1), 1.0)
        elif votes["sell"] > votes["buy"] and votes["sell"] > votes["hold"]:
            action = "sell"
            confidence = min(votes["sell"] / max(votes["buy"] + votes["sell"] + votes["hold"], 1), 1.0)
        else:
            action = "hold"
            confidence = 0.0

        regime = self._regime.get(symbol, "ranging")
        direction = self._direction.get(symbol, "neutral")
        volatility = self._volatility.get(symbol, "normal")

        if regime == "volatile" and confidence < 0.6:
            action = "hold"
            reasons.append("volatile_regime_override")

        if direction == "downtrend" and action == "buy" and confidence < 0.7:
            action = "hold"
            reasons.append("downtrend_override")

        if direction == "uptrend" and action == "sell" and confidence < 0.7:
            action = "hold"
            reasons.append("uptrend_override")

        return {
            "action": action,
            "confidence": round(confidence, 2),
            "reasons": reasons,
            "votes": votes,
            "regime": regime,
            "direction": direction,
            "volatility": volatility,
            "price": float(candles[-1].close) if candles else 0,
        }

    def get_latest_signal(self, symbol: str) -> dict:
        return self._last_signals.get(symbol, {"action": "hold"})
