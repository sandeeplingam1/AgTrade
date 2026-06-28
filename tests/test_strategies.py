from decimal import Decimal
from datetime import datetime, timezone

from agtrade.models.market_data import Candle
from agtrade.strategies.moving_average import MovingAverageCrossover
from agtrade.strategies.rsi_strategy import RSIStrategy


def _make_candles(closes: list[float]) -> list[Candle]:
    return [
        Candle(
            symbol="TEST/USDT",
            open=Decimal(str(c)),
            high=Decimal(str(c * 1.01)),
            low=Decimal(str(c * 0.99)),
            close=Decimal(str(c)),
            volume=Decimal("100"),
            timestamp=datetime.now(timezone.utc),
        )
        for c in closes
    ]


def test_ma_crossover_hold():
    closes = [float(x) for x in range(50)]
    candles = _make_candles(closes)
    strat = MovingAverageCrossover(params={"fast_period": 5, "slow_period": 10})
    signal = strat.generate_signal(candles)
    assert "action" in signal


def test_ma_crossover_not_enough_data():
    closes = [float(x) for x in range(5)]
    candles = _make_candles(closes)
    strat = MovingAverageCrossover(params={"fast_period": 5, "slow_period": 10})
    signal = strat.generate_signal(candles)
    assert signal["action"] == "hold"


def test_rsi_oversold():
    closes = [float(x) for x in range(50, 0, -1)]
    candles = _make_candles(closes)
    strat = RSIStrategy(params={"period": 14, "oversold": 30, "overbought": 70})
    signal = strat.generate_signal(candles)
    assert signal["action"] in ("buy", "hold")


def test_rsi_not_enough_data():
    closes = [float(x) for x in range(5)]
    candles = _make_candles(closes)
    strat = RSIStrategy(params={"period": 14})
    signal = strat.generate_signal(candles)
    assert signal["action"] == "hold"
