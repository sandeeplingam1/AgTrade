import logging
from decimal import Decimal
from datetime import datetime, timezone
from typing import Any

import httpx

from agtrade.exchanges.base import BaseExchange
from agtrade.models.market_data import Ticker, Candle, OrderBook, OrderBookLevel
from agtrade.models.order import Order, OrderSide, OrderType, OrderStatus
from agtrade.models.position import Position, Portfolio

logger = logging.getLogger(__name__)

BASE_URLS = {
    "main": "https://api.alpaca.markets",
    "testnet": "https://paper-api.alpaca.markets",
}


class AlpacaExchange(BaseExchange):
    def __init__(self, api_key: str = "", api_secret: str = "", testnet: bool = True):
        super().__init__(name="alpaca")
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = BASE_URLS["testnet" if testnet else "main"]
        self._client: httpx.AsyncClient | None = None
        self._data_client: httpx.AsyncClient | None = None

    async def connect(self):
        headers = {
            "APCA-API-KEY-ID": self.api_key,
            "APCA-API-SECRET-KEY": self.api_secret,
        }
        self._client = httpx.AsyncClient(base_url=self.base_url, headers=headers)
        self._data_client = httpx.AsyncClient(
            base_url="https://data.alpaca.markets", headers=headers
        )
        logger.info(f"Connected to Alpaca ({'paper' if 'paper' in self.base_url else 'live'})")

    async def disconnect(self):
        for client in [self._client, self._data_client]:
            if client:
                await client.aclose()
        self._client = None
        self._data_client = None

    async def _request(
        self, client: httpx.AsyncClient, method: str, path: str, params: dict = None
    ) -> Any:
        if client is None:
            raise RuntimeError("Not connected. Call connect() first.")
        response = await client.request(method, path, params=params)
        response.raise_for_status()
        return response.json()

    async def fetch_ticker(self, symbol: str) -> Ticker:
        data = await self._request(
            self._data_client, "GET", f"/v2/stocks/{symbol}/trades/latest"
        )
        trade = data.get("trade", {})
        return Ticker(
            symbol=symbol,
            bid=Decimal(str(trade.get("p", "0"))),
            ask=Decimal(str(trade.get("p", "0"))),
            last=Decimal(str(trade.get("p", "0"))),
            volume=Decimal(str(trade.get("s", "0"))),
            timestamp=datetime.now(timezone.utc),
        )

    async def fetch_candles(
        self, symbol: str, interval: str = "1h", limit: int = 100
    ) -> list[Candle]:
        timeframe_map = {"1m": "1Min", "5m": "5Min", "15m": "15Min", "1h": "1Hour", "1d": "1Day"}
        tf = timeframe_map.get(interval, "1Hour")
        data = await self._request(
            self._data_client, "GET", f"/v2/stocks/{symbol}/bars",
            params={"timeframe": tf, "limit": limit, "adjustment": "raw"},
        )
        candles = []
        for bar in data.get("bars", []):
            candles.append(
                Candle(
                    symbol=symbol,
                    open=Decimal(str(bar.get("o", "0"))),
                    high=Decimal(str(bar.get("h", "0"))),
                    low=Decimal(str(bar.get("l", "0"))),
                    close=Decimal(str(bar.get("c", "0"))),
                    volume=Decimal(str(bar.get("v", "0"))),
                    timestamp=datetime.fromisoformat(bar["t"]) if isinstance(bar.get("t"), str) else datetime.now(timezone.utc),
                )
            )
        return candles

    async def fetch_order_book(self, symbol: str, limit: int = 10) -> OrderBook:
        return OrderBook(
            symbol=symbol,
            bids=[],
            asks=[],
            timestamp=datetime.now(timezone.utc),
        )

    async def create_order(self, order: Order) -> Order:
        payload = {
            "symbol": order.symbol,
            "qty": str(order.quantity),
            "side": order.side.value,
            "type": order.type.value,
            "time_in_force": "day",
        }
        if order.type in (OrderType.LIMIT, OrderType.STOP_LIMIT) and order.price:
            payload["limit_price"] = str(order.price)
        if order.type in (OrderType.STOP, OrderType.STOP_LIMIT) and order.stop_price:
            payload["stop_price"] = str(order.stop_price)

        data = await self._request(self._client, "POST", "/v2/orders", params=payload)
        order.exchange_order_id = data.get("id", "")
        order.status = self._map_status(data.get("status", "new"))
        order.updated_at = datetime.now(timezone.utc)
        return order

    async def cancel_order(self, order_id: str, symbol: str) -> bool:
        try:
            await self._request(self._client, "DELETE", f"/v2/orders/{order_id}")
            return True
        except Exception:
            return False

    async def fetch_order(self, order_id: str, symbol: str) -> Order:
        data = await self._request(self._client, "GET", f"/v2/orders/{order_id}")
        return Order(
            id=data.get("id", order_id),
            symbol=data.get("symbol", symbol),
            side=OrderSide(data.get("side", "buy")),
            type=OrderType(data.get("type", "market")),
            quantity=Decimal(str(data.get("qty", "0"))),
            price=Decimal(data["limit_price"]) if data.get("limit_price") else None,
            status=self._map_status(data.get("status", "new")),
            filled_quantity=Decimal(str(data.get("filled_qty", "0"))),
            exchange_order_id=data.get("id", ""),
            exchange=self.name,
        )

    async def fetch_positions(self, symbols: list[str] = None) -> list[Position]:
        data = await self._request(self._client, "GET", "/v2/positions")
        positions = []
        for pos in data:
            if symbols and pos.get("symbol") not in symbols:
                continue
            positions.append(
                Position(
                    symbol=pos.get("symbol", ""),
                    quantity=Decimal(str(pos.get("qty", "0"))),
                    entry_price=Decimal(str(pos.get("avg_entry_price", "0"))),
                    current_price=Decimal(str(pos.get("current_price", "0"))),
                    unrealized_pnl=Decimal(str(pos.get("unrealized_pl", "0"))),
                    realized_pnl=Decimal(str(pos.get("realized_pl", "0"))),
                )
            )
        return positions

    async def fetch_balance(self) -> Portfolio:
        data = await self._request(self._client, "GET", "/v2/account")
        return Portfolio(
            total_equity=Decimal(str(data.get("equity", "0"))),
            cash=Decimal(str(data.get("cash", "0"))),
        )

    async def create_stop_loss(self, symbol: str, quantity: Decimal,
                                stop_price: Decimal, limit_price: Decimal = None) -> Order:
        payload = {
            "symbol": symbol,
            "qty": str(quantity),
            "side": "sell",
            "type": "stop",
            "stop_price": str(stop_price),
            "time_in_force": "day",
        }
        data = await self._request(self._client, "POST", "/v2/orders", params=payload)
        return Order(
            id=data.get("id", ""),
            symbol=symbol,
            side=OrderSide.SELL,
            type=OrderType.STOP,
            quantity=quantity,
            stop_price=stop_price,
            status=self._map_status(data.get("status", "new")),
            exchange_order_id=data.get("id", ""),
            exchange=self.name,
        )

    async def create_take_profit(self, symbol: str, quantity: Decimal,
                                  price: Decimal) -> Order:
        payload = {
            "symbol": symbol,
            "qty": str(quantity),
            "side": "sell",
            "type": "limit",
            "limit_price": str(price),
            "time_in_force": "day",
        }
        data = await self._request(self._client, "POST", "/v2/orders", params=payload)
        return Order(
            id=data.get("id", ""),
            symbol=symbol,
            side=OrderSide.SELL,
            type=OrderType.LIMIT,
            quantity=quantity,
            price=price,
            status=self._map_status(data.get("status", "new")),
            exchange_order_id=data.get("id", ""),
            exchange=self.name,
        )

    async def cancel_all_orders(self, symbol: str) -> bool:
        try:
            await self._request(self._client, "DELETE", "/v2/orders")
            return True
        except Exception:
            return False

    async def get_open_orders(self, symbol: str = "") -> list[dict]:
        try:
            data = await self._request(self._client, "GET", "/v2/orders")
            return data
        except Exception:
            return []

    def _map_status(self, status: str) -> OrderStatus:
        mapping = {
            "new": OrderStatus.OPEN,
            "accepted": OrderStatus.OPEN,
            "partially_filled": OrderStatus.PARTIALLY_FILLED,
            "filled": OrderStatus.FILLED,
            "canceled": OrderStatus.CANCELLED,
            "rejected": OrderStatus.REJECTED,
            "expired": OrderStatus.EXPIRED,
        }
        return mapping.get(status, OrderStatus.PENDING)
