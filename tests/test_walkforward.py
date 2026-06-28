from decimal import Decimal
from datetime import datetime, timezone

from agtrade.backtest.walkforward import walk_forward
from agtrade.backtest.data_loader import DataLoader
from agtrade.models.market_data import Candle
from agtrade.strategies.moving_average import MovingAverageCrossover


def _make_candles(closes: list[float]) -> list[Candle]:
    return [
        Candle(
            symbol="TEST",
            open=Decimal(str(c)),
            high=Decimal(str(c * 1.002)),
            low=Decimal(str(c * 0.998)),
            close=Decimal(str(c)),
            volume=Decimal("1000"),
            timestamp=datetime.now(timezone.utc),
        )
        for c in closes
    ]


def test_walk_forward_runs():
    closes = [100.0 + i * 0.05 for i in range(500)]
    candles = _make_candles(closes)

    def factory():
        return MovingAverageCrossover(params={"fast_period": 5, "slow_period": 10})

    result = walk_forward(
        candles=candles,
        strategy_factory=factory,
        train_pct=0.6,
        window_pct=0.3,
        step_pct=0.15,
        initial_capital=10000.0,
    )
    assert hasattr(result, "windows")
    assert hasattr(result, "in_sample_results")
    assert hasattr(result, "out_sample_results")
