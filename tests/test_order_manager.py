import pytest
from decimal import Decimal
from datetime import datetime, timezone

from agtrade.orders.manager import ActiveTrade, OrderManager
from agtrade.models.order import Order, OrderSide, OrderType


class FakeExchange:
    def __init__(self):
        self.orders = []
        self.cancelled = []

    async def create_order(self, order):
        self.orders.append(order)
        order.avg_fill_price = Decimal("100")
        order.exchange_order_id = f"exg_{len(self.orders)}"
        return order

    async def create_stop_loss(self, symbol, quantity, stop_price, limit_price=None):
        order = Order(
            id=f"sl_{symbol}",
            symbol=symbol,
            side=OrderSide.SELL,
            type=OrderType.STOP_LIMIT,
            quantity=quantity,
            stop_price=stop_price,
            exchange="test",
        )
        order.exchange_order_id = f"sl_{len(self.orders)}"
        self.orders.append(order)
        return order

    async def create_take_profit(self, symbol, quantity, price):
        order = Order(
            id=f"tp_{symbol}",
            symbol=symbol,
            side=OrderSide.SELL,
            type=OrderType.LIMIT,
            quantity=quantity,
            price=price,
            exchange="test",
        )
        order.exchange_order_id = f"tp_{len(self.orders)}"
        self.orders.append(order)
        return order

    async def cancel_order(self, order_id, symbol):
        self.cancelled.append(order_id)
        return True

    async def fetch_order(self, order_id, symbol):
        return Order(
            id=order_id,
            symbol=symbol,
            side=OrderSide.SELL,
            type=OrderType.LIMIT,
            quantity=Decimal("1"),
            exchange="test",
            status=None,
        )


def make_order(symbol="TEST", side=OrderSide.BUY):
    return Order(
        id="test_order",
        symbol=symbol,
        side=side,
        type=OrderType.MARKET,
        quantity=Decimal("1"),
        filled_quantity=Decimal("1"),
        exchange="test",
        created_at=datetime.now(timezone.utc),
    )


def test_active_trade_breakeven():
    trade = ActiveTrade(
        trade_id="test1",
        symbol="TEST",
        side="buy",
        entry_price=Decimal("100"),
        quantity=Decimal("1"),
        stop_loss_pct=0.02,
        take_profit_pct=0.05,
    )
    assert trade.breakeven_activated is False
    trade.update_highest(102)
    assert trade.breakeven_activated is True
    assert trade.stop_loss_price > 100


def test_active_trade_trailing_stop():
    trade = ActiveTrade(
        trade_id="test1",
        symbol="TEST",
        side="buy",
        entry_price=Decimal("100"),
        quantity=Decimal("1"),
        stop_loss_pct=0.02,
    )
    trade.update_highest(102)
    trade.update_highest(110)
    assert trade.highest_price == 110
    assert trade.stop_loss_price >= 107.8


def test_active_trade_serialization():
    trade = ActiveTrade(
        trade_id="test1",
        symbol="TEST",
        side="buy",
        entry_price=Decimal("100"),
        quantity=Decimal("1"),
    )
    data = trade.to_dict()
    restored = ActiveTrade.from_dict(data)
    assert restored.symbol == "TEST"
    assert restored.entry_price == 100.0
    assert restored.quantity == 1.0


@pytest.mark.asyncio
async def test_order_manager_start_trade():
    exchange = FakeExchange()
    om = OrderManager(exchange, state_path="/tmp/test_om.json")
    order = make_order()
    om.start_trade(order, Decimal("100"), stop_loss_pct=0.02, take_profit_pct=0.05)
    assert "TEST" in om.active_trades
    assert om.active_trades["TEST"].status == "active"

    import os
    if os.path.exists("/tmp/test_om.json"):
        os.remove("/tmp/test_om.json")


@pytest.mark.asyncio
async def test_order_manager_close_all():
    exchange = FakeExchange()
    om = OrderManager(exchange, state_path="/tmp/test_om_close.json")
    order = make_order()
    om.start_trade(order, Decimal("100"))
    await om.close_all()
    assert len(om.active_trades) == 0

    import os
    if os.path.exists("/tmp/test_om_close.json"):
        os.remove("/tmp/test_om_close.json")
