import logging
from copy import deepcopy
from decimal import Decimal
from typing import Any, Callable

from agtrade.backtest.metrics import BacktestResult, compute_metrics
from agtrade.models.market_data import Candle
from agtrade.models.order import Order, OrderSide, OrderType, OrderStatus
from agtrade.strategies.base import BaseStrategy

logger = logging.getLogger(__name__)


class BacktestEngine:
    def __init__(
        self,
        initial_capital: float = 10000.0,
        commission_pct: float = 0.001,
        slippage_pct: float = 0.001,
    ):
        self.initial_capital = initial_capital
        self.commission_pct = commission_pct
        self.slippage_pct = slippage_pct

    def run(
        self,
        candles: list[Candle],
        strategy: BaseStrategy,
        symbol: str = "ASSET",
    ) -> BacktestResult:
        capital = float(self.initial_capital)
        position = 0.0
        entries: list[dict] = []
        equity_curve = [capital]
        trades = []

        for i in range(len(candles)):
            candle = candles[i]
            current_price = float(candle.close)

            if i >= 20:
                available = candles[: i + 1]
            else:
                available = candles[: i + 1]

            if len(available) < 20:
                equity_curve.append(capital)
                continue

            signal = strategy.generate_signal(available)
            action = signal.get("action", "hold")
            confidence = signal.get("confidence", 0.5)

            open_orders = [e for e in entries if e["status"] == "open"]

            for entry in open_orders:
                if entry["side"] == "buy":
                    stop = entry.get("stop_loss", 0)
                    target = entry.get("take_profit", 0)
                    if stop and current_price <= stop:
                        exit_pnl = (stop / entry["price"] - 1) * entry["capital"]
                        exit_pnl -= entry["capital"] * self.commission_pct
                        capital += entry["capital"] + exit_pnl
                        position -= entry["quantity"]
                        entry["status"] = "closed"
                        trades.append({
                            "symbol": symbol,
                            "side": "buy",
                            "entry_price": entry["price"],
                            "exit_price": stop,
                            "quantity": entry["quantity"],
                            "pnl": round(exit_pnl, 2),
                            "pnl_pct": round((stop / entry["price"] - 1) * 100, 2),
                            "exit_reason": "stop_loss",
                            "entry_time": entry["time"].isoformat() if hasattr(entry["time"], "isoformat") else str(entry["time"]),
                        })
                    elif target and current_price >= target:
                        exit_pnl = (target / entry["price"] - 1) * entry["capital"]
                        exit_pnl -= entry["capital"] * self.commission_pct
                        capital += entry["capital"] + exit_pnl
                        position -= entry["quantity"]
                        entry["status"] = "closed"
                        trades.append({
                            "symbol": symbol,
                            "side": "buy",
                            "entry_price": entry["price"],
                            "exit_price": target,
                            "quantity": entry["quantity"],
                            "pnl": round(exit_pnl, 2),
                            "pnl_pct": round((target / entry["price"] - 1) * 100, 2),
                            "exit_reason": "take_profit",
                            "entry_time": entry["time"].isoformat() if hasattr(entry["time"], "isoformat") else str(entry["time"]),
                        })

            if action == "buy" and position == 0 and confidence >= 0.5:
                alloc_pct = min(confidence, 1.0) * 0.5
                order_capital = capital * alloc_pct
                slippage = current_price * self.slippage_pct
                fill_price = current_price + slippage
                quantity = order_capital / fill_price
                commission = order_capital * self.commission_pct
                cost = order_capital + commission
                if cost <= capital:
                    capital -= cost
                    position += quantity
                    entries.append({
                        "price": fill_price,
                        "quantity": quantity,
                        "capital": order_capital,
                        "side": "buy",
                        "status": "open",
                        "stop_loss": fill_price * 0.97,
                        "take_profit": fill_price * 1.05,
                        "time": candle.timestamp,
                    })

            elif action == "sell" and position > 0:
                fill_price = current_price * (1 - self.slippage_pct)
                exit_value = position * fill_price
                commission = exit_value * self.commission_pct
                gross_pnl = exit_value - commission
                to_close = deepcopy(entries)
                entries = []
                position = 0.0
                capital += gross_pnl

                for e in to_close:
                    epnl = (fill_price / e["price"] - 1) * e["capital"]
                    epnl -= e["capital"] * self.commission_pct
                    trades.append({
                        "symbol": symbol,
                        "side": "sell",
                        "entry_price": e["price"],
                        "exit_price": fill_price,
                        "quantity": e["quantity"],
                        "pnl": round(epnl, 2),
                        "pnl_pct": round((fill_price / e["price"] - 1) * 100, 2),
                        "exit_reason": "signal",
                        "entry_time": e["time"].isoformat() if hasattr(e["time"], "isoformat") else str(e["time"]),
                    })

            equity = capital + position * current_price
            equity_curve.append(equity)

        holdings_value = position * float(candles[-1].close) if candles else 0
        final_equity = capital + holdings_value

        if position > 0:
            for e in entries:
                if e["status"] == "open":
                    pnl = (float(candles[-1].close) / e["price"] - 1) * e["capital"]
                    trades.append({
                        "symbol": symbol,
                        "side": "sell",
                        "entry_price": e["price"],
                        "exit_price": float(candles[-1].close),
                        "quantity": e["quantity"],
                        "pnl": round(pnl, 2),
                        "pnl_pct": round((float(candles[-1].close) / e["price"] - 1) * 100, 2),
                        "exit_reason": "end_of_test",
                    })

        result = compute_metrics(equity_curve, trades, self.initial_capital)
        return result
