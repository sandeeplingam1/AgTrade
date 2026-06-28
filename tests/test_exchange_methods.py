import pytest
from decimal import Decimal

from agtrade.exchanges.base import BaseExchange
from agtrade.models.order import Order, OrderSide, OrderType


def test_base_exchange_default_implementations():
    class MinimalExchange(BaseExchange):
        def __init__(self):
            super().__init__(name="minimal")

        async def connect(self): pass
        async def disconnect(self): pass
        async def fetch_ticker(self, symbol): pass
        async def fetch_candles(self, symbol, interval="1h", limit=100): return []
        async def fetch_order_book(self, symbol, limit=10): pass
        async def create_order(self, order): return order
        async def cancel_order(self, order_id, symbol): return True
        async def fetch_order(self, order_id, symbol): pass
        async def fetch_positions(self, symbols=None): return []
        async def fetch_balance(self): pass

    ex = MinimalExchange()

    import asyncio

    async def test():
        try:
            await ex.create_stop_loss("TEST", Decimal("1"), Decimal("90"))
            assert False, "Should have raised NotImplementedError"
        except NotImplementedError:
            pass

        try:
            await ex.create_take_profit("TEST", Decimal("1"), Decimal("110"))
            assert False, "Should have raised NotImplementedError"
        except NotImplementedError:
            pass

        try:
            await ex.cancel_all_orders("TEST")
            assert False, "Should have raised NotImplementedError"
        except NotImplementedError:
            pass

        orders = await ex.get_open_orders("TEST")
        assert orders == []

    import asyncio
    asyncio.run(test())


def test_binance_exchange_imports():
    from agtrade.exchanges.binance import BinanceExchange
    ex = BinanceExchange(api_key="", api_secret="", testnet=True)
    assert ex.name == "binance"
    assert "testnet" in ex.base_url
