"""Run a backtest on historical data to validate a strategy.

Usage:
    python examples/run_backtest.py

This generates synthetic price data and runs the strategy through:
1. Full backtest with metrics (Sharpe, drawdown, win rate)
2. Walk-forward analysis (train on 60%, test on 40%, rolling windows)
3. Monte Carlo simulation (1000 randomized paths)
"""

import sys
import os
from decimal import Decimal
from datetime import datetime, timezone, timedelta
import random

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agtrade.backtest.engine import BacktestEngine
from agtrade.backtest.metrics import compute_metrics
from agtrade.backtest.walkforward import walk_forward
from agtrade.backtest.monte_carlo import monte_carlo
from agtrade.models.market_data import Candle
from agtrade.strategies.moving_average import MovingAverageCrossover
from agtrade.strategies.rsi_strategy import RSIStrategy


def generate_synthetic_data(days: int = 365) -> list[Candle]:
    price = 100.0
    candles = []
    for i in range(days):
        change = random.gauss(0, 0.02)
        price *= (1 + change)
        candles.append(Candle(
            symbol="SYNTH/USD",
            open=Decimal(str(round(price * (1 - random.random() * 0.005), 2))),
            high=Decimal(str(round(price * (1 + random.random() * 0.02), 2))),
            low=Decimal(str(round(price * (1 - random.random() * 0.02), 2))),
            close=Decimal(str(round(price, 2))),
            volume=Decimal(str(random.randint(1000, 100000))),
            timestamp=datetime.now(timezone.utc) - timedelta(days=days - i),
        ))
    return candles


def main():
    print("=" * 60)
    print("  AgTrade Backtest Suite")
    print("=" * 60)

    print("\nGenerating synthetic market data (365 days)...")
    candles = generate_synthetic_data(365)
    print(f"  Generated {len(candles)} daily candles")

    strategy = MovingAverageCrossover(params={"fast_period": 10, "slow_period": 30})
    engine = BacktestEngine(initial_capital=10000.0, commission_pct=0.001, slippage_pct=0.001)

    print("\n--- Full Backtest ---")
    result = engine.run(candles, strategy, symbol="SYNTH/USD")
    print(result.summary())

    print("\n--- Walk-Forward Analysis ---")
    def strategy_factory():
        return MovingAverageCrossover(params={"fast_period": 10, "slow_period": 30})

    wf = walk_forward(candles, strategy_factory, train_pct=0.6, window_pct=0.3, step_pct=0.15)
    print(wf.summary())

    print("\n--- Monte Carlo Simulation ---")
    if result.trades:
        mc = monte_carlo(result.trades, initial_capital=10000.0, num_simulations=1000)
        print(f"  Simulations:       {mc['num_simulations']}")
        print(f"  Median Return:     {mc['median_return_pct']:>+8.2f}%")
        print(f"  % Profitable:      {mc['pct_positive']:>8.1f}%")
        print(f"  95% VaR:           {mc['var_95']:>+8.2f}%")
        print(f"  Worst Case:        {mc['worst_return_pct']:>+8.2f}%")
        print(f"  Best Case:         {mc['best_return_pct']:>+8.2f}%")
    else:
        print("  No trades generated - strategy may need tuning")

    print("\n" + "=" * 60)
    print("  Backtest complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
