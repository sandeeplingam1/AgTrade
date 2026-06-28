from decimal import Decimal
from datetime import datetime, timezone

from agtrade.analysis.regime import MarketRegime
from agtrade.models.market_data import Candle


def _make_candles(closes: list[float], spread: float = 1.005) -> list[Candle]:
    return [
        Candle(
            symbol="TEST",
            open=Decimal(str(c)),
            high=Decimal(str(c * spread)),
            low=Decimal(str(c / spread)),
            close=Decimal(str(c)),
            volume=Decimal("1000"),
            timestamp=datetime.now(timezone.utc),
        )
        for c in closes
    ]


def test_regime_detection_ranging():
    closes = [100 + (i % 5) for i in range(60)]
    candles = _make_candles(closes, spread=1.002)
    regime = MarketRegime.detect(candles)
    assert regime in ("ranging", "trending")


def test_regime_detection_trending():
    closes = [100 + i for i in range(60)]
    candles = _make_candles(closes, spread=1.002)
    regime = MarketRegime.detect(candles)
    assert regime in ("trending", "strong_trend")


def test_trend_direction():
    candles = _make_candles([100 + i for i in range(30)])
    direction = MarketRegime.trend_direction(candles)
    assert direction == "uptrend"

    candles = _make_candles([100 - i for i in range(30)])
    direction = MarketRegime.trend_direction(candles)
    assert direction == "downtrend"


def test_volatility_level():
    candles = _make_candles([100 + (i % 2) for i in range(30)], spread=1.001)
    vol = MarketRegime.volatility_level(candles)
    assert vol in ("normal", "low")
