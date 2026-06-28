import logging
from typing import Any, Callable

from agtrade.backtest.engine import BacktestEngine
from agtrade.backtest.metrics import BacktestResult
from agtrade.models.market_data import Candle
from agtrade.strategies.base import BaseStrategy

logger = logging.getLogger(__name__)


class WalkForwardResult:
    def __init__(self):
        self.windows: list[dict[str, Any]] = []
        self.in_sample_results: list[BacktestResult] = []
        self.out_sample_results: list[BacktestResult] = []

    @property
    def avg_in_sample_return(self) -> float:
        if not self.in_sample_results:
            return 0.0
        return sum(r.total_return_pct for r in self.in_sample_results) / len(self.in_sample_results)

    @property
    def avg_out_sample_return(self) -> float:
        if not self.out_sample_results:
            return 0.0
        return sum(r.total_return_pct for r in self.out_sample_results) / len(self.out_sample_results)

    @property
    def out_sample_sharpe(self) -> float:
        if not self.out_sample_results:
            return 0.0
        sharpes = [r.sharpe_ratio for r in self.out_sample_results if r.sharpe_ratio != 0]
        return sum(sharpes) / len(sharpes) if sharpes else 0.0

    @property
    def avg_max_drawdown(self) -> float:
        if not self.out_sample_results:
            return 0.0
        return sum(r.max_drawdown_pct for r in self.out_sample_results) / len(self.out_sample_results)

    def summary(self) -> str:
        lines = [
            "=" * 50,
            "WALK-FORWARD ANALYSIS",
            "=" * 50,
            f"Windows analyzed:    {len(self.windows)}",
            f"Avg In-Sample Return: {self.avg_in_sample_return:>+8.2f}%",
            f"Avg Out-Sample Return:{self.avg_out_sample_return:>+8.2f}%",
            f"Out-Sample Sharpe:   {self.out_sample_sharpe:>8.2f}",
            f"Avg Max Drawdown:    {self.avg_max_drawdown:>8.2f}%",
            "-" * 50,
        ]
        for i, w in enumerate(self.windows):
            lines.append(f"  Window {i+1}: IS={w['in_sample_return']:.1f}% OOS={w['out_sample_return']:.1f}%")
        lines.append("=" * 50)
        norm = "PASS" if self.avg_out_sample_return > 0 else "FAIL"
        lines.append(f"VERDICT: {norm} - Strategy {'shows' if self.avg_out_sample_return > 0 else 'fails to show'} out-of-sample edge")
        lines.append("=" * 50)
        return "\n".join(lines)


def walk_forward(
    candles: list[Candle],
    strategy_factory: Callable[..., BaseStrategy],
    train_pct: float = 0.6,
    window_pct: float = 0.3,
    step_pct: float = 0.15,
    initial_capital: float = 10000.0,
    commission_pct: float = 0.001,
    slippage_pct: float = 0.001,
) -> WalkForwardResult:
    result = WalkForwardResult()
    engine = BacktestEngine(
        initial_capital=initial_capital,
        commission_pct=commission_pct,
        slippage_pct=slippage_pct,
    )

    n = len(candles)
    window_size = int(n * window_pct)
    step_size = int(n * step_pct)

    if window_size < 100:
        logger.warning(f"Window size too small ({window_size}), minimum 100 candles recommended")
        return result

    i = 0
    while i + window_size <= n:
        window = candles[i : i + window_size]
        train_end = int(len(window) * train_pct)
        train_data = window[:train_end]
        test_data = window[train_end:]

        if len(train_data) < 50 or len(test_data) < 20:
            i += step_size
            continue

        strategy = strategy_factory()
        in_sample = engine.run(train_data, strategy, symbol=candles[0].symbol if candles else "ASSET")
        strategy2 = strategy_factory()
        out_sample = engine.run(test_data, strategy2, symbol=candles[0].symbol if candles else "ASSET")

        result.in_sample_results.append(in_sample)
        result.out_sample_results.append(out_sample)
        result.windows.append({
            "train_start": i,
            "train_end": i + train_end,
            "test_start": i + train_end,
            "test_end": i + len(window),
            "in_sample_return": in_sample.total_return_pct,
            "in_sample_sharpe": in_sample.sharpe_ratio,
            "out_sample_return": out_sample.total_return_pct,
            "out_sample_sharpe": out_sample.sharpe_ratio,
        })

        logger.info(
            f"Window {len(result.windows)}: IS={in_sample.total_return_pct:.1f}% "
            f"(Sharpe {in_sample.sharpe_ratio:.2f}) | "
            f"OOS={out_sample.total_return_pct:.1f}% "
            f"(Sharpe {out_sample.sharpe_ratio:.2f})"
        )

        i += step_size

    return result
