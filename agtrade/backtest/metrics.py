import math
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any


@dataclass
class BacktestResult:
    total_return_pct: float = 0.0
    annualized_return_pct: float = 0.0
    sharpe_ratio: float = 0.0
    sortino_ratio: float = 0.0
    max_drawdown_pct: float = 0.0
    win_rate: float = 0.0
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    profit_factor: float = 0.0
    avg_win_pct: float = 0.0
    avg_loss_pct: float = 0.0
    expectancy: float = 0.0
    calmar_ratio: float = 0.0
    equity_curve: list[float] = field(default_factory=list)
    drawdown_curve: list[float] = field(default_factory=list)
    trades: list[dict] = field(default_factory=list)

    def summary(self) -> str:
        lines = [
            "=" * 50,
            "BACKTEST RESULTS",
            "=" * 50,
            f"Total Return:      {self.total_return_pct:>+8.2f}%",
            f"Annualized Return: {self.annualized_return_pct:>+8.2f}%",
            f"Sharpe Ratio:      {self.sharpe_ratio:>8.2f}",
            f"Sortino Ratio:     {self.sortino_ratio:>8.2f}",
            f"Max Drawdown:      {self.max_drawdown_pct:>8.2f}%",
            f"Calmar Ratio:      {self.calmar_ratio:>8.2f}",
            f"Win Rate:          {self.win_rate:>8.1f}%",
            f"Total Trades:      {self.total_trades:>8d}",
            f"Profit Factor:     {self.profit_factor:>8.2f}",
            f"Expectancy:        {self.expectancy:>+8.2f}%",
            f"Avg Win:           {self.avg_win_pct:>+8.2f}%",
            f"Avg Loss:          {self.avg_loss_pct:>8.2f}%",
            "=" * 50,
        ]
        return "\n".join(lines)

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_return_pct": round(self.total_return_pct, 2),
            "annualized_return_pct": round(self.annualized_return_pct, 2),
            "sharpe_ratio": round(self.sharpe_ratio, 2),
            "sortino_ratio": round(self.sortino_ratio, 2),
            "max_drawdown_pct": round(self.max_drawdown_pct, 2),
            "win_rate": round(self.win_rate, 1),
            "total_trades": self.total_trades,
            "profit_factor": round(self.profit_factor, 2),
            "expectancy": round(self.expectancy, 2),
            "calmar_ratio": round(self.calmar_ratio, 2),
        }


def compute_metrics(
    equity_curve: list[float],
    trades: list[dict],
    initial_capital: float = 10000.0,
    trading_days: int = 252,
) -> BacktestResult:
    result = BacktestResult()

    if not equity_curve:
        return result

    result.equity_curve = equity_curve
    final_equity = equity_curve[-1]
    result.total_return_pct = ((final_equity - initial_capital) / initial_capital) * 100

    n_periods = len(equity_curve)
    if n_periods > 1:
        result.annualized_return_pct = (
            (1 + result.total_return_pct / 100) ** (trading_days / n_periods) - 1
        ) * 100

    returns = []
    for i in range(1, len(equity_curve)):
        if equity_curve[i - 1] > 0:
            returns.append((equity_curve[i] - equity_curve[i - 1]) / equity_curve[i - 1])

    if returns:
        avg_return = sum(returns) / len(returns)
        std_dev = (sum((r - avg_return) ** 2 for r in returns) / len(returns)) ** 0.5
        result.sharpe_ratio = (avg_return / std_dev * (trading_days ** 0.5)) if std_dev > 0 else 0.0

        neg_returns = [r for r in returns if r < 0]
        if neg_returns:
            downside_std = (sum(r ** 2 for r in neg_returns) / len(neg_returns)) ** 0.5
            result.sortino_ratio = (avg_return / downside_std * (trading_days ** 0.5)) if downside_std > 0 else 0.0

    peak = equity_curve[0]
    max_dd = 0.0
    dd_curve = []
    for val in equity_curve:
        if val > peak:
            peak = val
        dd = ((peak - val) / peak) * 100 if peak > 0 else 0
        dd_curve.append(dd)
        if dd > max_dd:
            max_dd = dd
    result.max_drawdown_pct = max_dd
    result.drawdown_curve = dd_curve

    result.calmar_ratio = (result.annualized_return_pct / max_dd) if max_dd > 0 else 0.0

    result.trades = trades
    result.total_trades = len(trades)
    if trades:
        result.winning_trades = sum(1 for t in trades if t.get("pnl", 0) > 0)
        result.losing_trades = result.total_trades - result.winning_trades
        result.win_rate = (result.winning_trades / result.total_trades) * 100 if result.total_trades > 0 else 0.0

        gross_profit = sum(t["pnl"] for t in trades if t.get("pnl", 0) > 0)
        gross_loss = abs(sum(t["pnl"] for t in trades if t.get("pnl", 0) < 0))
        result.profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else float("inf")

        wins = [t["pnl_pct"] for t in trades if t.get("pnl", 0) > 0]
        losses = [t["pnl_pct"] for t in trades if t.get("pnl", 0) < 0]
        result.avg_win_pct = sum(wins) / len(wins) if wins else 0.0
        result.avg_loss_pct = sum(losses) / len(losses) if losses else 0.0

        result.expectancy = (result.win_rate / 100 * result.avg_win_pct) - (
            (1 - result.win_rate / 100) * abs(result.avg_loss_pct)
        )

    return result
