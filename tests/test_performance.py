from decimal import Decimal
from datetime import datetime, timezone

from agtrade.analysis.performance import PerformanceTracker, TradeRecord
from agtrade.models.order import Order, OrderSide, OrderType


def test_trade_record_win():
    order = Order(
        id="test1",
        symbol="BTC/USDT",
        side=OrderSide.BUY,
        type=OrderType.MARKET,
        quantity=Decimal("1"),
        filled_quantity=Decimal("1"),
        avg_fill_price=Decimal("50000"),
    )
    exit_order = Order(
        id="test2",
        symbol="BTC/USDT",
        side=OrderSide.SELL,
        type=OrderType.MARKET,
        quantity=Decimal("1"),
        filled_quantity=Decimal("1"),
        avg_fill_price=Decimal("55000"),
    )
    record = TradeRecord(order, exit_order)
    assert record.won is True
    assert record.pnl == Decimal("5000")


def test_trade_record_loss():
    order = Order(
        id="test1",
        symbol="BTC/USDT",
        side=OrderSide.BUY,
        type=OrderType.MARKET,
        quantity=Decimal("1"),
        filled_quantity=Decimal("1"),
        avg_fill_price=Decimal("50000"),
    )
    exit_order = Order(
        id="test2",
        symbol="BTC/USDT",
        side=OrderSide.SELL,
        type=OrderType.MARKET,
        quantity=Decimal("1"),
        filled_quantity=Decimal("1"),
        avg_fill_price=Decimal("45000"),
    )
    record = TradeRecord(order, exit_order)
    assert record.won is False
    assert record.pnl == Decimal("-5000")


def test_performance_tracker_init():
    tracker = PerformanceTracker(data_dir="/tmp/agtrade_test")
    assert tracker.trade_count == 0
    assert tracker.win_rate == 0.0
    assert tracker.total_pnl == 0.0
