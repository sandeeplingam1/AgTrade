import asyncio
import logging
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from agtrade.core.agent import BaseAgent
from agtrade.exchanges.base import BaseExchange
from agtrade.models.order import Order, OrderSide, OrderType
from agtrade.models.position import Portfolio
from agtrade.orders.manager import OrderManager

logger = logging.getLogger(__name__)


class SmartExecutionAgent(BaseAgent):
    def __init__(self, exchange: BaseExchange, event_bus, order_manager: OrderManager = None,
                 config: dict[str, Any] = None):
        super().__init__(name="execution_agent", event_bus=event_bus, config=config)
        self.exchange = exchange
        self.om = order_manager or OrderManager(exchange, state_path=f"{config.get('data_dir', 'data')}/active_trades.json")
        self._last_portfolio: Portfolio | None = None
        self._check_interval = int(config.get("trade_check_interval", 10))
        self._use_limit_orders = bool(config.get("use_limit_orders", False))
        self._limit_order_offset = float(config.get("limit_order_offset", 0.001))

    async def on_start(self):
        await super().on_start()
        self.event_bus.subscribe("approved_signal", self._on_approved_signal)
        self.event_bus.subscribe("cancel_order", self._on_cancel_order)
        self.event_bus.subscribe("portfolio_update", self._on_portfolio_update)
        self._task = asyncio.create_task(self._trade_monitor())

    async def on_event(self, event_type: str, **data):
        if event_type == "close_position":
            await self._close_position(data.get("symbol", ""), data.get("quantity"))
        elif event_type == "close_all":
            await self._close_all()

    async def _trade_monitor(self):
        while self._running:
            try:
                if self.om.active_trades:
                    exits = await self.om.check_protective_orders()
                    for trade_exit in exits:
                        self.emit("trade_closed", trade=trade_exit)
                        logger.info(
                            f"EXIT {trade_exit['symbol']}: "
                            f"{trade_exit['exit_reason']} | "
                            f"PnL={trade_exit['pnl_pct']:+.2f}%"
                        )
                await asyncio.sleep(self._check_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Trade monitor error: {e}")
                await asyncio.sleep(5)

    async def _on_portfolio_update(self, **data):
        self._last_portfolio = data.get("portfolio")

    async def _on_approved_signal(self, **data):
        symbol = data.get("symbol", "")
        signal = data.get("signal", {})
        action = signal.get("action", "hold")
        risk_params = data.get("risk_params", {})
        ticker = data.get("ticker")

        if action == "buy":
            portfolio = self._last_portfolio
            equity = portfolio.total_equity if portfolio else Decimal("10000")
            mid_price = Decimal("0")
            if ticker and hasattr(ticker, "ask") and ticker.ask > 0 and hasattr(ticker, "bid") and ticker.bid > 0:
                mid_price = (ticker.ask + ticker.bid) / Decimal("2")
            elif ticker and hasattr(ticker, "ask") and ticker.ask > 0:
                mid_price = ticker.ask
            elif ticker and hasattr(ticker, "last") and ticker.last > 0:
                mid_price = ticker.last
            if mid_price <= 0:
                mid_price = Decimal("1")

            max_pct = Decimal(str(risk_params.get("max_position_size_pct", 0.25)))
            order_value = equity * max_pct
            quantity = order_value / mid_price

            use_limit = self._use_limit_orders
            order_type = OrderType.LIMIT if use_limit else OrderType.MARKET
            order_price = mid_price * Decimal(str(1 - self._limit_order_offset)) if use_limit else None

            order = Order(
                id=f"exec_{symbol}_{datetime.now(timezone.utc).timestamp()}",
                symbol=symbol,
                side=OrderSide.BUY,
                type=order_type,
                quantity=quantity,
                price=order_price,
                exchange=self.exchange.name,
            )

            try:
                filled = await self.exchange.create_order(order)
                self.emit("order_created", order=filled)
                if filled.status.value in ("filled", "partially_filled"):
                    actual_price = filled.avg_fill_price or (order_price or mid_price)
                    self.om.start_trade(
                        order=filled,
                        entry_price=actual_price,
                        stop_loss_pct=float(risk_params.get("stop_loss_pct", 0.02)),
                        take_profit_pct=float(risk_params.get("take_profit_pct", 0.05)),
                    )
                    self.emit("order_filled", order=filled)
                    pct = float((order_value / equity) * 100) if equity > 0 else 0
                    fee_type = "maker" if use_limit else "taker"
                    logger.info(f"BUY {quantity:.6f} {symbol} @ ~{actual_price:.2f} ({pct:.1f}%) [{fee_type}]")
            except Exception as e:
                logger.error(f"BUY failed for {symbol}: {e}")

        elif action == "sell":
            portfolio = self._last_portfolio
            if not portfolio or symbol not in portfolio.positions:
                logger.warning(f"No position to sell for {symbol}")
                return
            position = portfolio.positions[symbol]
            quantity = abs(position.quantity)
            if symbol in self.om.active_trades:
                del self.om.active_trades[symbol]

            order = Order(
                id=f"exec_{symbol}_{datetime.now(timezone.utc).timestamp()}",
                symbol=symbol,
                side=OrderSide.SELL,
                type=OrderType.MARKET,
                quantity=quantity,
                exchange=self.exchange.name,
            )
            try:
                filled = await self.exchange.create_order(order)
                self.emit("order_created", order=filled)
                if filled.status.value in ("filled", "partially_filled"):
                    self.emit("order_filled", order=filled)
                    entry_price = float(position.entry_price)
                    exit_price = float(filled.avg_fill_price or position.current_price)
                    pnl = (exit_price - entry_price) * float(quantity)
                    pnl_pct = ((exit_price / entry_price) - 1) * 100 if entry_price > 0 else 0
                    trade_data = {
                        "symbol": symbol,
                        "side": "sell",
                        "entry_price": entry_price,
                        "exit_price": exit_price,
                        "quantity": float(quantity),
                        "pnl": round(pnl, 2),
                        "pnl_pct": round(pnl_pct, 2),
                        "exit_reason": "signal",
                    }
                    self.emit("trade_closed", trade=trade_data)
                    logger.info(f"SELL {quantity:.6f} {symbol} | PnL={pnl_pct:+.2f}%")
            except Exception as e:
                logger.error(f"SELL failed for {symbol}: {e}")

    async def _on_cancel_order(self, **data):
        pass

    async def _close_position(self, symbol: str, quantity: Decimal = None):
        if quantity is None and self._last_portfolio and symbol in self._last_portfolio.positions:
            quantity = abs(self._last_portfolio.positions[symbol].quantity)
        if not quantity or quantity <= 0:
            return
        order = Order(
            id=f"close_{symbol}",
            symbol=symbol,
            side=OrderSide.SELL,
            type=OrderType.MARKET,
            quantity=quantity,
            exchange=self.exchange.name,
        )
        try:
            filled = await self.exchange.create_order(order)
            self.emit("order_filled", order=filled)
        except Exception as e:
            logger.error(f"Close position failed for {symbol}: {e}")

    async def _close_all(self):
        price = Decimal("0")
        if self._last_portfolio and self._last_portfolio.positions:
            for sym, pos in self._last_portfolio.positions.items():
                price = pos.current_price
                break
        await self.om.close_all(float(price))
