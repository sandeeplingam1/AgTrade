from decimal import Decimal
from datetime import datetime, timezone

from agtrade.backtest.engine import BacktestEngine
from agtrade.backtest.metrics import compute_metrics
from agtrade.backtest.monte_carlo import monte_carlo
from agtrade.backtest.data_loader import DataLoader
from agtrade.models.market_data import Candle
from agtrade.strategies.moving_average import MovingAverageCrossover


def _make_candles(closes: list[float]) -> list[Candle]:
    return [
        Candle(
            symbol="TEST",
            open=Decimal(str(c)),
            high=Decimal(str(c * 1.005)),
            low=Decimal(str(c * 0.995)),
            close=Decimal(str(c)),
            volume=Decimal("1000"),
            timestamp=datetime.now(timezone.utc),
        )
        for c in closes
    ]


def test_backtest_metrics():
    equity = [10000, 10100, 10200, 10150, 10300]
    trades = [
        {"pnl": 100, "pnl_pct": 1.0},
        {"pnl": -50, "pnl_pct": -0.5},
        {"pnl": 150, "pnl_pct": 1.5},
    ]
    result = compute_metrics(equity, trades, initial_capital=10000.0)
    assert result.total_return_pct == 3.0
    assert result.total_trades == 3
    assert result.winning_trades == 2
    assert result.win_rate == pytest.approx(66.7, rel=0.1)


def test_backtest_engine_runs():
    closes = [100.0 + i * 0.1 for i in range(100)]
    candles = _make_candles(closes)
    engine = BacktestEngine(initial_capital=10000.0, commission_pct=0.0, slippage_pct=0.0)
    strategy = MovingAverageCrossover(params={"fast_period": 5, "slow_period": 10})
    result = engine.run(candles, strategy, symbol="TEST")
    assert result.total_trades >= 0
    assert len(result.equity_curve) > 10


def test_monte_carlo():
    trades = [
        {"pnl_pct": 1.0},
        {"pnl_pct": -0.5},
        {"pnl_pct": 2.0},
        {"pnl_pct": -1.0},
        {"pnl_pct": 1.5},
    ]
    result = monte_carlo(trades, num_simulations=100)
    assert result["num_simulations"] == 100
    assert "median_return_pct" in result
    assert "var_95" in result
    assert "cvar_90" in result


def test_monte_carlo_empty():
    result = monte_carlo([], num_simulations=10)
    assert result["num_simulations"] == 0


def test_data_loader_resample():
    candles = _make_candles([100, 102, 104, 106, 108])
    resampled = DataLoader.resample(candles, 60)
    assert len(resampled) <= len(candles)
    assert resampled[0].open == candles[0].open


def test_data_loader_split():
    candles = _make_candles(list(range(100)))
    train, test = DataLoader.split_train_test(candles, train_pct=0.7)
    assert len(train) == 70
    assert len(test) == 30


import pytest
