import asyncio
import json
import logging
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Optional

from agtrade.exchanges.base import BaseExchange
from agtrade.models.order import Order, OrderSide, OrderType

logger = logging.getLogger(__name__)


class ActiveTrade:
    def __init__(self, trade_id: str, symbol: str, side: str,
                 entry_price: Decimal, quantity: Decimal,
                 stop_loss_pct: float = 0.02, take_profit_pct: float = 0.05,
                 sl_order_id: str = "", tp_order_id: str = ""):
        self.trade_id = trade_id
        self.symbol = symbol
        self.side = side
        self.entry_price = float(entry_price)
        self.quantity = float(quantity)
        self.stop_loss_pct = stop_loss_pct
        self.take_profit_pct = take_profit_pct
        self.stop_loss_price = self.entry_price * (1 - stop_loss_pct)
        self.take_profit_price = self.entry_price * (1 + take_profit_pct)
        self.sl_order_id = sl_order_id
        self.tp_order_id = tp_order_id
        self.highest_price = self.entry_price
        self.breakeven_activated = False
        self.entry_time = datetime.now(timezone.utc).isoformat()
        self.max_hold_hours = 48
        self.status = "active"

    def update_highest(self, price: float):
        if price > self.highest_price:
            self.highest_price = price
            if not self.breakeven_activated and price >= self.entry_price * 1.008:
                self.breakeven_activated = True
                self.stop_loss_price = self.entry_price * 1.001
                logger.info(f"[{self.symbol}] Breakeven stop activated")
            if self.breakeven_activated:
                new_stop = self.highest_price * (1 - self.stop_loss_pct)
                if new_stop > self.stop_loss_price:
                    self.stop_loss_price = new_stop

    def should_exit_by_time(self) -> bool:
        if not self.entry_time:
            return False
        try:
            entered = datetime.fromisoformat(self.entry_time)
            elapsed = (datetime.now(timezone.utc) - entered).total_seconds() / 3600
            return elapsed >= self.max_hold_hours
        except Exception:
            return False

    def to_dict(self) -> dict:
        return {
            "trade_id": self.trade_id,
            "symbol": self.symbol,
            "side": self.side,
            "entry_price": self.entry_price,
            "quantity": self.quantity,
            "stop_loss_pct": self.stop_loss_pct,
            "take_profit_pct": self.take_profit_pct,
            "stop_loss_price": self.stop_loss_price,
            "take_profit_price": self.take_profit_price,
            "sl_order_id": self.sl_order_id,
            "tp_order_id": self.tp_order_id,
            "highest_price": self.highest_price,
            "breakeven_activated": self.breakeven_activated,
            "entry_time": self.entry_time,
            "status": self.status,
        }

    @staticmethod
    def from_dict(data: dict) -> "ActiveTrade":
        trade = ActiveTrade(
            trade_id=data.get("trade_id", ""),
            symbol=data.get("symbol", ""),
            side=data.get("side", "buy"),
            entry_price=Decimal(str(data.get("entry_price", "0"))),
            quantity=Decimal(str(data.get("quantity", "0"))),
            stop_loss_pct=float(data.get("stop_loss_pct", 0.02)),
            take_profit_pct=float(data.get("take_profit_pct", 0.05)),
            sl_order_id=data.get("sl_order_id", ""),
            tp_order_id=data.get("tp_order_id", ""),
        )
        trade.highest_price = float(data.get("highest_price", trade.entry_price))
        trade.breakeven_activated = bool(data.get("breakeven_activated", False))
        trade.entry_time = data.get("entry_time", datetime.now(timezone.utc).isoformat())
        trade.status = data.get("status", "active")
        return trade


class OrderManager:
    def __init__(self, exchange: BaseExchange, state_path: str = "data/active_trades.json"):
        self.exchange = exchange
        self.state_path = Path(state_path)
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.active_trades: dict[str, ActiveTrade] = {}
        self._load_state()

    def start_trade(self, order: Order, entry_price: Decimal,
                    stop_loss_pct: float = 0.02, take_profit_pct: float = 0.05):
        trade_id = f"{order.symbol}_{datetime.now(timezone.utc).timestamp()}"
        trade = ActiveTrade(
            trade_id=trade_id,
            symbol=order.symbol,
            side=order.side.value if hasattr(order.side, 'value') else str(order.side),
            entry_price=entry_price,
            quantity=order.filled_quantity or order.quantity,
            stop_loss_pct=stop_loss_pct,
            take_profit_pct=take_profit_pct,
        )
        self.active_trades[trade.symbol] = trade
        self._save_state()
        logger.info(f"Trade opened: {order.symbol} @ {entry_price}")
        try:
            asyncio.ensure_future(self._place_protective_orders(trade))
        except RuntimeError:
            pass

    async def _place_protective_orders(self, trade: ActiveTrade):
        try:
            sl_qty = Decimal(str(trade.quantity))
            tp_qty = Decimal(str(trade.quantity))

            sl_order = await self.exchange.create_stop_loss(
                symbol=trade.symbol,
                quantity=sl_qty,
                stop_price=Decimal(str(trade.stop_loss_price)),
            )
            trade.sl_order_id = sl_order.exchange_order_id or sl_order.id
            logger.info(f"Stop-loss placed: {trade.symbol} @ {trade.stop_loss_price:.2f}")

            tp_order = await self.exchange.create_take_profit(
                symbol=trade.symbol,
                quantity=tp_qty,
                price=Decimal(str(trade.take_profit_price)),
            )
            trade.tp_order_id = tp_order.exchange_order_id or tp_order.id
            logger.info(f"Take-profit placed: {trade.symbol} @ {trade.take_profit_price:.2f}")

            self._save_state()
        except NotImplementedError:
            logger.warning("Exchange does not support server-side SL/TP orders")
        except Exception as e:
            logger.error(f"Failed to place protective orders: {e}")

    async def update_trade(self, symbol: str, current_price: float):
        trade = self.active_trades.get(symbol)
        if not trade or trade.status != "active":
            return
        trade.update_highest(current_price)
        if trade.breakeven_activated and trade.sl_order_id:
            try:
                await self.exchange.cancel_order(trade.sl_order_id, trade.symbol)
                sl_order = await self.exchange.create_stop_loss(
                    symbol=trade.symbol,
                    quantity=Decimal(str(trade.quantity)),
                    stop_price=Decimal(str(trade.stop_loss_price)),
                )
                trade.sl_order_id = sl_order.exchange_order_id or sl_order.id
            except Exception as e:
                logger.debug(f"Trailing stop update failed: {e}")
        self._save_state()

    async def check_protective_orders(self) -> list[dict]:
        exits = []
        to_remove = []
        for symbol, trade in self.active_trades.items():
            if trade.status != "active":
                continue
            try:
                if trade.sl_order_id:
                    sl_order = await self.exchange.fetch_order(trade.sl_order_id, trade.symbol)
                    if sl_order.status.value in ("filled", "partially_filled"):
                        pnl = (float(sl_order.avg_fill_price or trade.stop_loss_price) - trade.entry_price) * trade.quantity
                        exits.append({
                            "symbol": symbol,
                            "entry_price": trade.entry_price,
                            "exit_price": float(sl_order.avg_fill_price or trade.stop_loss_price),
                            "quantity": trade.quantity,
                            "pnl": round(pnl, 2),
                            "pnl_pct": round((float(sl_order.avg_fill_price or trade.stop_loss_price) / trade.entry_price - 1) * 100, 2),
                            "exit_reason": "stop_loss",
                            "side": "sell",
                        })
                        trade.status = "closed"
                        to_remove.append(symbol)
                        await self._cancel_protective_orders(trade)

                if trade.tp_order_id:
                    tp_order = await self.exchange.fetch_order(trade.tp_order_id, trade.symbol)
                    if tp_order.status.value in ("filled", "partially_filled"):
                        pnl = (float(tp_order.avg_fill_price or trade.take_profit_price) - trade.entry_price) * trade.quantity
                        exits.append({
                            "symbol": symbol,
                            "entry_price": trade.entry_price,
                            "exit_price": float(tp_order.avg_fill_price or trade.take_profit_price),
                            "quantity": trade.quantity,
                            "pnl": round(pnl, 2),
                            "pnl_pct": round((float(tp_order.avg_fill_price or trade.take_profit_price) / trade.entry_price - 1) * 100, 2),
                            "exit_reason": "take_profit",
                            "side": "sell",
                        })
                        trade.status = "closed"
                        to_remove.append(symbol)
                        await self._cancel_protective_orders(trade)

                if trade.should_exit_by_time():
                    logger.info(f"Time stop for {symbol}")
                    await self._cancel_protective_orders(trade)
                    await self._market_exit(trade)
                    to_remove.append(symbol)
            except Exception as e:
                logger.error(f"Check protective orders error for {symbol}: {e}")

        for symbol in to_remove:
            if symbol in self.active_trades:
                del self.active_trades[symbol]
        self._save_state()
        return exits

    async def _cancel_protective_orders(self, trade: ActiveTrade):
        if trade.sl_order_id:
            try:
                await self.exchange.cancel_order(trade.sl_order_id, trade.symbol)
            except Exception:
                pass
        if trade.tp_order_id:
            try:
                await self.exchange.cancel_order(trade.tp_order_id, trade.symbol)
            except Exception:
                pass

    async def _market_exit(self, trade: ActiveTrade):
        try:
            from agtrade.models.order import Order, OrderSide, OrderType
            order = Order(
                id=f"exit_{trade.symbol}_{datetime.now(timezone.utc).timestamp()}",
                symbol=trade.symbol,
                side=OrderSide.SELL,
                type=OrderType.MARKET,
                quantity=Decimal(str(trade.quantity)),
                exchange=self.exchange.name,
            )
            await self.exchange.create_order(order)
        except Exception as e:
            logger.error(f"Market exit failed for {trade.symbol}: {e}")

    async def close_all(self):
        for symbol in list(self.active_trades.keys()):
            trade = self.active_trades[symbol]
            await self._cancel_protective_orders(trade)
            await self._market_exit(trade)
        self.active_trades.clear()
        self._save_state()

    def _save_state(self):
        try:
            data = {sym: t.to_dict() for sym, t in self.active_trades.items()}
            with open(self.state_path, "w") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save active trades: {e}")

    def _load_state(self):
        try:
            if self.state_path.exists():
                with open(self.state_path) as f:
                    data = json.load(f)
                for symbol, trade_data in data.items():
                    self.active_trades[symbol] = ActiveTrade.from_dict(trade_data)
                if self.active_trades:
                    logger.warning(f"Recovered {len(self.active_trades)} active trades from {self.state_path}")
        except Exception as e:
            logger.error(f"Failed to load active trades: {e}")
