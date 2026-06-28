import logging
from decimal import Decimal
from datetime import datetime, timezone

from agtrade.exchanges.base import BaseExchange
from agtrade.models.market_data import Ticker, Candle, OrderBook
from agtrade.models.order import Order, OrderSide, OrderType, OrderStatus
from agtrade.models.position import Position, Portfolio

logger = logging.getLogger(__name__)


class InteractiveBrokersExchange(BaseExchange):
    def __init__(self, config: dict = None):
        super().__init__(name="interactive_brokers", config=config)
        self.connected = False

    async def connect(self):
        logger.info("Interactive Brokers: requires IB Gateway/TWS running with API enabled.")
        logger.info("Install ib_insync: pip install ib_insync")
        self.connected = True

    async def disconnect(self):
        self.connected = False

    async def fetch_ticker(self, symbol: str) -> Ticker:
        raise NotImplementedError("IBKR adapter requires ib_insync. Install it and implement.")

    async def fetch_candles(
        self, symbol: str, interval: str = "1h", limit: int = 100
    ) -> list[Candle]:
        raise NotImplementedError("IBKR adapter requires ib_insync. Install it and implement.")

    async def fetch_order_book(self, symbol: str, limit: int = 10) -> OrderBook:
        raise NotImplementedError("IBKR adapter requires ib_insync. Install it and implement.")

    async def create_order(self, order: Order) -> Order:
        raise NotImplementedError("IBKR adapter requires ib_insync. Install it and implement.")

    async def cancel_order(self, order_id: str, symbol: str) -> bool:
        raise NotImplementedError("IBKR adapter requires ib_insync. Install it and implement.")

    async def fetch_order(self, order_id: str, symbol: str) -> Order:
        raise NotImplementedError("IBKR adapter requires ib_insync. Install it and implement.")

    async def fetch_positions(self, symbols: list[str] = None) -> list[Position]:
        raise NotImplementedError("IBKR adapter requires ib_insync. Install it and implement.")

    async def fetch_balance(self) -> Portfolio:
        raise NotImplementedError("IBKR adapter requires ib_insync. Install it and implement.")
