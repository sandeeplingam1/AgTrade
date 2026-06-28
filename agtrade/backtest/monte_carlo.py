import logging
import random
from typing import Any

from agtrade.backtest.metrics import BacktestResult, compute_metrics

logger = logging.getLogger(__name__)


def monte_carlo(
    trades: list[dict],
    initial_capital: float = 10000.0,
    num_simulations: int = 10000,
    confidence_levels: list[float] = None,
) -> dict[str, Any]:
    if confidence_levels is None:
        confidence_levels = [0.95, 0.99]

    if not trades:
        return {
            "num_simulations": 0,
            "median_return_pct": 0.0,
            "mean_return_pct": 0.0,
            "pct_positive": 0.0,
            "pct_negative": 0.0,
            "worst_return_pct": 0.0,
            "best_return_pct": 0.0,
            "var_95": 0.0,
            "var_99": 0.0,
        }

    trade_pnl_pcts = [t["pnl_pct"] for t in trades if "pnl_pct" in t]

    if not trade_pnl_pcts:
        return {
            "num_simulations": 0,
            "error": "No trade PnL percentages available",
        }

    final_returns = []
    for _ in range(num_simulations):
        capital = initial_capital
        for _ in range(len(trade_pnl_pcts)):
            r = random.choice(trade_pnl_pcts)
            capital *= 1 + r / 100
        final_returns.append((capital - initial_capital) / initial_capital * 100)

    final_returns.sort()
    median = final_returns[len(final_returns) // 2]
    mean = sum(final_returns) / len(final_returns)
    positive = sum(1 for r in final_returns if r > 0)
    negative = sum(1 for r in final_returns if r <= 0)

    result = {
        "num_simulations": num_simulations,
        "num_trades_sampled": len(trade_pnl_pcts),
        "median_return_pct": round(median, 2),
        "mean_return_pct": round(mean, 2),
        "pct_positive": round(positive / num_simulations * 100, 1),
        "pct_negative": round(negative / num_simulations * 100, 1),
        "worst_return_pct": round(final_returns[0], 2),
        "best_return_pct": round(final_returns[-1], 2),
    }

    for cl in confidence_levels:
        idx = int((1 - cl) * num_simulations)
        result[f"var_{int(cl * 100)}"] = round(final_returns[idx], 2)

    worst_10pct = int(num_simulations * 0.1)
    avg_worst = sum(final_returns[:worst_10pct]) / worst_10pct
    result["cvar_90"] = round(avg_worst, 2)

    logger.info(
        f"Monte Carlo ({num_simulations} sims): median={median:.1f}%, "
        f"positive={positive/num_simulations*100:.0f}%, "
        f"95% VaR={result['var_95']}%"
    )

    return result
