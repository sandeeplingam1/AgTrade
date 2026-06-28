import logging
from decimal import Decimal
from typing import Any

from agtrade.strategies.base import BaseStrategy
from agtrade.models.market_data import Candle
from agtrade.utils.indicators import compute_sma

logger = logging.getLogger(__name__)


class MovingAverageCrossover(BaseStrategy):
    def __init__(self, params: dict[str, Any] = None):
        params = params or {}
        super().__init__(name="moving_average_crossover", params=params)
        self.fast_period = int(params.get("fast_period", 10))
        self.slow_period = int(params.get("slow_period", 30))

    def generate_signal(self, candles: list[Candle]) -> dict[str, Any]:
        if len(candles) < self.slow_period:
            return {"action": "hold", "reason": "Not enough data"}

        closes = [c.close for c in candles]
        fast_ma = compute_sma(closes, self.fast_period)
        slow_ma = compute_sma(closes, self.slow_period)

        if len(fast_ma) < 2 or len(slow_ma) < 2:
            return {"action": "hold", "reason": "Not enough MA data"}

        current_fast = fast_ma[-1]
        current_slow = slow_ma[-1]
        prev_fast = fast_ma[-2]
        prev_slow = slow_ma[-2]

        if prev_fast <= prev_slow and current_fast > current_slow:
            logger.info(f"BUY signal: fast MA ({current_fast:.2f}) crossed above slow MA ({current_slow:.2f})")
            return {
                "action": "buy",
                "reason": "Golden cross (fast MA crossed above slow MA)",
                "fast_ma": float(current_fast),
                "slow_ma": float(current_slow),
                "price": float(closes[-1]),
                "confidence": 0.7,
            }
        elif prev_fast >= prev_slow and current_fast < current_slow:
            logger.info(f"SELL signal: fast MA ({current_fast:.2f}) crossed below slow MA ({current_slow:.2f})")
            return {
                "action": "sell",
                "reason": "Death cross (fast MA crossed below slow MA)",
                "fast_ma": float(current_fast),
                "slow_ma": float(current_slow),
                "price": float(closes[-1]),
                "confidence": 0.7,
                "quantity": 0,
            }

        return {"action": "hold", "reason": "No crossover detected"}
