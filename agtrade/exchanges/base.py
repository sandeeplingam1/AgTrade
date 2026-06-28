from abc import ABC, abstractmethod
from decimal import Decimal

from agtrade.models.market_data import Ticker, Candle, OrderBook
from agtrade.models.order import Order
from agtrade.models.position import Position, Portfolio


class BaseExchange(ABC):
    def __init__(self, name: str, config: dict = None):
        self.name = name
        self.config = config or {}

    @abstractmethod
    async def connect(self):
        ...

    @abstractmethod
    async def disconnect(self):
        ...

    @abstractmethod
    async def fetch_ticker(self, symbol: str) -> Ticker:
        ...

    @abstractmethod
    async def fetch_candles(
        self, symbol: str, interval: str = "1h", limit: int = 100
    ) -> list[Candle]:
        ...

    @abstractmethod
    async def fetch_order_book(self, symbol: str, limit: int = 10) -> OrderBook:
        ...

    @abstractmethod
    async def create_order(self, order: Order) -> Order:
        ...

    @abstractmethod
    async def cancel_order(self, order_id: str, symbol: str) -> bool:
        ...

    @abstractmethod
    async def fetch_order(self, order_id: str, symbol: str) -> Order:
        ...

    @abstractmethod
    async def fetch_positions(self, symbols: list[str] = None) -> list[Position]:
        ...

    @abstractmethod
    async def fetch_balance(self) -> Portfolio:
        ...

    async def create_stop_loss(self, symbol: str, quantity: Decimal,
                                stop_price: Decimal, limit_price: Decimal = None) -> Order:
        raise NotImplementedError

    async def create_take_profit(self, symbol: str, quantity: Decimal,
                                  price: Decimal) -> Order:
        raise NotImplementedError

    async def cancel_all_orders(self, symbol: str) -> bool:
        raise NotImplementedError

    async def get_open_orders(self, symbol: str = "") -> list[dict]:
        return []
