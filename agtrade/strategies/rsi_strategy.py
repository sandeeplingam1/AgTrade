import logging
from decimal import Decimal
from typing import Any

from agtrade.strategies.base import BaseStrategy
from agtrade.models.market_data import Candle
from agtrade.utils.indicators import compute_rsi

logger = logging.getLogger(__name__)


class RSIStrategy(BaseStrategy):
    def __init__(self, params: dict[str, Any] = None):
        params = params or {}
        super().__init__(name="rsi_strategy", params=params)
        self.period = int(params.get("period", 14))
        self.overbought = float(params.get("overbought", 70))
        self.oversold = float(params.get("oversold", 30))

    def generate_signal(self, candles: list[Candle]) -> dict[str, Any]:
        if len(candles) < self.period + 1:
            return {"action": "hold", "reason": "Not enough data"}

        closes = [c.close for c in candles]
        rsi = compute_rsi(closes, self.period)

        if rsi is None:
            return {"action": "hold", "reason": "Could not compute RSI"}

        current_price = float(closes[-1])

        if rsi <= self.oversold:
            logger.info(f"BUY signal: RSI={rsi:.1f} (oversold)")
            return {
                "action": "buy",
                "reason": f"Oversold (RSI={rsi:.1f})",
                "rsi": rsi,
                "price": current_price,
                "confidence": 0.65,
            }
        elif rsi >= self.overbought:
            logger.info(f"SELL signal: RSI={rsi:.1f} (overbought)")
            return {
                "action": "sell",
                "reason": f"Overbought (RSI={rsi:.1f})",
                "rsi": rsi,
                "price": current_price,
                "confidence": 0.65,
                "quantity": 0,
            }

        return {"action": "hold", "reason": f"RSI={rsi:.1f} in neutral zone"}
