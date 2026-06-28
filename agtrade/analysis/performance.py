import json
import logging
import os
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from agtrade.models.order import Order

logger = logging.getLogger(__name__)


class TradeRecord:
    def __init__(self, order: Order, exit_order: Order = None):
        self.symbol = order.symbol
        self.entry_price = order.avg_fill_price or Decimal("0")
        self.entry_time = order.created_at
        self.quantity = order.filled_quantity
        self.exit_price = exit_order.avg_fill_price if exit_order else None
        self.exit_time = exit_order.created_at if exit_order else None
        self.pnl = Decimal("0")
        self.pnl_pct = 0.0
        self.won = False
        if self.exit_price and self.entry_price > 0:
            self.pnl = (self.exit_price - self.entry_price) * self.quantity
            self.pnl_pct = float((self.exit_price - self.entry_price) / self.entry_price * 100)
            self.won = self.pnl > 0

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "entry_price": float(self.entry_price),
            "entry_time": self.entry_time.isoformat() if self.entry_time else "",
            "quantity": float(self.quantity),
            "exit_price": float(self.exit_price) if self.exit_price else None,
            "exit_time": self.exit_time.isoformat() if self.exit_time else "",
            "pnl": float(self.pnl),
            "pnl_pct": self.pnl_pct,
            "won": self.won,
        }


class PerformanceTracker:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.trades: list[TradeRecord] = []
        self._load()

    def record_entry(self, order: Order):
        self.trades.append(TradeRecord(order))
        self._save()

    def record_exit(self, entry_order: Order, exit_order: Order):
        for trade in self.trades:
            if trade.symbol == entry_order.symbol and trade.exit_price is None:
                trade.exit_price = exit_order.avg_fill_price
                trade.exit_time = exit_order.created_at
                if trade.entry_price > 0:
                    trade.pnl = (trade.exit_price - trade.entry_price) * trade.quantity
                    trade.pnl_pct = float((trade.exit_price - trade.entry_price) / trade.entry_price * 100)
                    trade.won = trade.pnl > 0
                break
        self._save()

    @property
    def win_rate(self) -> float:
        if not self.trades:
            return 0.0
        wins = sum(1 for t in self.trades if t.won)
        return wins / len(self.trades)

    @property
    def total_pnl(self) -> float:
        return float(sum(t.pnl for t in self.trades if t.pnl is not None))

    @property
    def sharpe_ratio(self) -> float:
        returns = [t.pnl_pct for t in self.trades if t.exit_price is not None]
        if len(returns) < 2:
            return 0.0
        avg_return = sum(returns) / len(returns)
        std = (sum((r - avg_return) ** 2 for r in returns) / (len(returns) - 1)) ** 0.5
        if std == 0:
            return 0.0
        return avg_return / std * (252 ** 0.5)

    @property
    def trade_count(self) -> int:
        return len(self.trades)

    def get_strategy_weights(self) -> dict[str, float]:
        if not self.trades:
            return {}
        weights = {}
        return weights

    def summary(self) -> dict[str, Any]:
        return {
            "total_trades": self.trade_count,
            "win_rate": round(self.win_rate * 100, 1),
            "total_pnl": round(self.total_pnl, 2),
            "sharpe_ratio": round(self.sharpe_ratio, 2),
        }

    def _save(self):
        path = self.data_dir / "trades.json"
        try:
            with open(path, "w") as f:
                json.dump([t.to_dict() for t in self.trades], f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save trades: {e}")

    def _load(self):
        path = self.data_dir / "trades.json"
        if path.exists():
            try:
                with open(path) as f:
                    data = json.load(f)
                for d in data:
                    trade = TradeRecord.__new__(TradeRecord)
                    for k, v in d.items():
                        setattr(trade, k, v)
                    self.trades.append(trade)
            except Exception as e:
                logger.error(f"Failed to load trades: {e}")
