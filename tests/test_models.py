from decimal import Decimal
from agtrade.models.position import Position, Portfolio
from agtrade.models.order import Order, OrderSide, OrderType, OrderStatus


def test_position_pnl():
    pos = Position(
        symbol="BTC/USDT",
        quantity=Decimal("1"),
        entry_price=Decimal("50000"),
        current_price=Decimal("55000"),
    )
    assert pos.unrealized_pnl == Decimal("0")
    assert pos.pnl_percent == 10.0


def test_portfolio_exposure():
    port = Portfolio(cash=Decimal("10000"))
    pos = Position(
        symbol="BTC/USDT",
        quantity=Decimal("1"),
        entry_price=Decimal("50000"),
        current_price=Decimal("50000"),
    )
    port.positions["BTC/USDT"] = pos
    assert port.exposure == Decimal("50000")
    assert port.positions_count == 1


def test_order_defaults():
    order = Order(
        id="test1",
        symbol="BTC/USDT",
        side=OrderSide.BUY,
        type=OrderType.MARKET,
        quantity=Decimal("0.1"),
    )
    assert order.status == OrderStatus.PENDING
    assert order.filled_quantity == Decimal("0")
