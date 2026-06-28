import logging
from decimal import Decimal
from typing import Optional

from agtrade.models.market_data import Candle

logger = logging.getLogger(__name__)


class MarketRegime:
    TRENDING = "trending"
    RANGING = "ranging"
    VOLATILE = "volatile"
    STRONG_TREND = "strong_trend"

    @staticmethod
    def detect(candles: list[Candle]) -> str:
        if len(candles) < 30:
            return MarketRegime.RANGING

        closes = [float(c.close) for c in candles]
        highs = [float(c.high) for c in candles]
        lows = [float(c.low) for c in candles]

        atr = MarketRegime._compute_atr(highs, lows, closes, 14)
        avg_price = sum(closes) / len(closes)
        atr_pct = atr / avg_price if avg_price > 0 else 0

        adx = MarketRegime._compute_adx(highs, lows, closes, 14)

        if atr_pct > 0.03:
            if adx > 30:
                return MarketRegime.STRONG_TREND
            return MarketRegime.VOLATILE

        if adx > 25:
            return MarketRegime.TRENDING

        return MarketRegime.RANGING

    @staticmethod
    def trend_direction(candles: list[Candle]) -> str:
        if len(candles) < 20:
            return "neutral"
        closes = [float(c.close) for c in candles]
        sma_short = sum(closes[-5:]) / 5
        sma_long = sum(closes[-20:]) / 20
        if sma_short > sma_long * 1.02:
            return "uptrend"
        elif sma_short < sma_long * 0.98:
            return "downtrend"
        return "neutral"

    @staticmethod
    def volatility_level(candles: list[Candle]) -> str:
        if len(candles) < 20:
            return "normal"
        highs = [float(c.high) for c in candles]
        lows = [float(c.low) for c in candles]
        closes = [float(c.close) for c in candles]

        atr = MarketRegime._compute_atr(highs, lows, closes, 14)
        avg_price = sum(closes[-20:]) / 20
        atr_pct = atr / avg_price if avg_price > 0 else 0

        if atr_pct > 0.04:
            return "very_high"
        elif atr_pct > 0.025:
            return "high"
        elif atr_pct < 0.01:
            return "low"
        return "normal"

    @staticmethod
    def _compute_atr(highs: list[float], lows: list[float], closes: list[float], period: int) -> float:
        if len(highs) < period + 1:
            return 0.0
        tr_values = []
        for i in range(1, len(highs)):
            hl = highs[i] - lows[i]
            hc = abs(highs[i] - closes[i - 1])
            lc = abs(lows[i] - closes[i - 1])
            tr_values.append(max(hl, hc, lc))
        if len(tr_values) < period:
            return sum(tr_values) / len(tr_values) if tr_values else 0.0
        return sum(tr_values[-period:]) / period

    @staticmethod
    def _compute_adx(highs: list[float], lows: list[float], closes: list[float], period: int) -> float:
        if len(highs) < period * 2:
            return 0.0
        tr_values = []
        plus_dm = []
        minus_dm = []
        for i in range(1, len(highs)):
            tr = max(highs[i] - lows[i], abs(highs[i] - closes[i - 1]), abs(lows[i] - closes[i - 1]))
            tr_values.append(tr)
            up_move = highs[i] - highs[i - 1]
            down_move = lows[i - 1] - lows[i]
            if up_move > down_move and up_move > 0:
                plus_dm.append(up_move)
            else:
                plus_dm.append(0.0)
            if down_move > up_move and down_move > 0:
                minus_dm.append(down_move)
            else:
                minus_dm.append(0.0)

        if not tr_values:
            return 0.0

        atr = sum(tr_values[-period:]) / period if len(tr_values) >= period else sum(tr_values) / len(tr_values)
        if atr == 0:
            return 0.0

        avg_plus = sum(plus_dm[-period:]) / period if len(plus_dm) >= period else sum(plus_dm) / max(len(plus_dm), 1)
        avg_minus = sum(minus_dm[-period:]) / period if len(minus_dm) >= period else sum(minus_dm) / max(len(minus_dm), 1)

        plus_di = 100 * avg_plus / atr
        minus_di = 100 * avg_minus / atr
        dx = abs(plus_di - minus_di) / (plus_di + minus_di) * 100 if (plus_di + minus_di) > 0 else 0
        return dx
