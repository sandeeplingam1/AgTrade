import hashlib
import hmac
import logging
import time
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
    "main": "https://api.binance.com",
    "testnet": "https://testnet.binance.vision",
}


class BinanceExchange(BaseExchange):
    def __init__(self, api_key: str = "", api_secret: str = "", testnet: bool = True):
        super().__init__(name="binance")
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = BASE_URLS["testnet" if testnet else "main"]
        self._client: httpx.AsyncClient | None = None

    async def connect(self):
        self._client = httpx.AsyncClient(base_url=self.base_url)
        logger.info(f"Connected to Binance ({'testnet' if 'testnet' in self.base_url else 'main'})")

    async def disconnect(self):
        if self._client:
            await self._client.aclose()
            self._client = None

    def _sign(self, params: dict) -> dict:
        query = "&".join(f"{k}={v}" for k, v in sorted(params.items()))
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    async def _request(
        self, method: str, path: str, signed: bool = False, params: dict = None
    ) -> Any:
        if self._client is None:
            raise RuntimeError("Not connected. Call connect() first.")
        headers = {}
        params = params or {}
        if signed:
            params["timestamp"] = int(time.time() * 1000)
            params = self._sign(params)
            headers["X-MBX-APIKEY"] = self.api_key
        response = await self._client.request(method, path, params=params, headers=headers)
        response.raise_for_status()
        return response.json()

    async def fetch_ticker(self, symbol: str) -> Ticker:
        data = await self._request("GET", "/api/v3/ticker/bookTicker", params={"symbol": symbol})
        ticker_data = await self._request("GET", "/api/v3/ticker/24hr", params={"symbol": symbol})
        return Ticker(
            symbol=symbol,
            bid=Decimal(data["bidPrice"]),
            ask=Decimal(data["askPrice"]),
            last=Decimal(ticker_data.get("lastPrice", "0")),
            volume=Decimal(ticker_data.get("volume", "0")),
            timestamp=datetime.now(timezone.utc),
        )

    async def fetch_candles(
        self, symbol: str, interval: str = "1h", limit: int = 100
    ) -> list[Candle]:
        data = await self._request(
            "GET", "/api/v3/klines",
            params={"symbol": symbol, "interval": interval, "limit": limit},
        )
        candles = []
        for entry in data:
            candles.append(
                Candle(
                    symbol=symbol,
                    open=Decimal(entry[1]),
                    high=Decimal(entry[2]),
                    low=Decimal(entry[3]),
                    close=Decimal(entry[4]),
                    volume=Decimal(entry[5]),
                    timestamp=datetime.fromtimestamp(entry[0] / 1000, tz=timezone.utc),
                )
            )
        return candles

    async def fetch_order_book(self, symbol: str, limit: int = 10) -> OrderBook:
        data = await self._request(
            "GET", "/api/v3/depth",
            params={"symbol": symbol, "limit": limit},
        )
        return OrderBook(
            symbol=symbol,
            bids=[OrderBookLevel(Decimal(p), Decimal(q)) for p, q in data["bids"]],
            asks=[OrderBookLevel(Decimal(p), Decimal(q)) for p, q in data["asks"]],
            timestamp=datetime.now(timezone.utc),
        )

    async def create_order(self, order: Order) -> Order:
        params = {
            "symbol": order.symbol,
            "side": order.side.value.upper(),
            "type": order.type.value.upper(),
            "quantity": str(order.quantity),
        }
        if order.type in (OrderType.LIMIT, OrderType.STOP_LIMIT) and order.price:
            params["price"] = str(order.price)
        if order.type in (OrderType.STOP, OrderType.STOP_LIMIT) and order.stop_price:
            params["stopPrice"] = str(order.stop_price)

        data = await self._request("POST", "/api/v3/order", signed=True, params=params)
        order.exchange_order_id = data.get("orderId", "")
        order.status = OrderStatus.OPEN
        if data.get("status") == "FILLED":
            order.status = OrderStatus.FILLED
            order.filled_quantity = Decimal(data.get("executedQty", "0"))
            if data.get("cummulativeQuoteQty"):
                filled_value = Decimal(data["cummulativeQuoteQty"])
                if order.filled_quantity > 0:
                    order.avg_fill_price = filled_value / order.filled_quantity
        order.updated_at = datetime.now(timezone.utc)
        return order

    async def cancel_order(self, order_id: str, symbol: str) -> bool:
        try:
            await self._request(
                "DELETE", "/api/v3/order",
                signed=True,
                params={"symbol": symbol, "orderId": order_id},
            )
            return True
        except Exception:
            return False

    async def cancel_all_orders(self, symbol: str) -> bool:
        try:
            await self._request(
                "DELETE", "/api/v3/openOrders",
                signed=True,
                params={"symbol": symbol},
            )
            return True
        except Exception:
            return False

    async def get_open_orders(self, symbol: str = "") -> list[dict]:
        params = {}
        if symbol:
            params["symbol"] = symbol
        data = await self._request("GET", "/api/v3/openOrders", signed=True, params=params)
        return data

    async def create_stop_loss(self, symbol: str, quantity: Decimal, stop_price: Decimal,
                                limit_price: Decimal = None) -> Order:
        if limit_price is None:
            limit_price = stop_price * Decimal("0.99")
        params = {
            "symbol": symbol,
            "side": "SELL",
            "type": "STOP_LOSS_LIMIT",
            "quantity": str(quantity),
            "price": str(limit_price),
            "stopPrice": str(stop_price),
            "timeInForce": "GTC",
        }
        data = await self._request("POST", "/api/v3/order", signed=True, params=params)
        return Order(
            id=str(data.get("orderId", "")),
            symbol=symbol,
            side=OrderSide.SELL,
            type=OrderType.STOP_LIMIT,
            quantity=quantity,
            stop_price=stop_price,
            price=limit_price,
            status=OrderStatus.OPEN,
            exchange_order_id=str(data.get("orderId", "")),
            exchange=self.name,
        )

    async def create_take_profit(self, symbol: str, quantity: Decimal,
                                  price: Decimal) -> Order:
        params = {
            "symbol": symbol,
            "side": "SELL",
            "type": "LIMIT",
            "quantity": str(quantity),
            "price": str(price),
            "timeInForce": "GTC",
        }
        data = await self._request("POST", "/api/v3/order", signed=True, params=params)
        return Order(
            id=str(data.get("orderId", "")),
            symbol=symbol,
            side=OrderSide.SELL,
            type=OrderType.LIMIT,
            quantity=quantity,
            price=price,
            status=OrderStatus.OPEN,
            exchange_order_id=str(data.get("orderId", "")),
            exchange=self.name,
        )

    async def fetch_order(self, order_id: str, symbol: str) -> Order:
        data = await self._request(
            "GET", "/api/v3/order",
            signed=True,
            params={"symbol": symbol, "orderId": order_id},
        )
        return Order(
            id=str(data.get("orderId", order_id)),
            symbol=symbol,
            side=OrderSide.BUY if data.get("side") == "BUY" else OrderSide.SELL,
            type=OrderType(data.get("type", "market").lower()),
            quantity=Decimal(data.get("origQty", "0")),
            price=Decimal(data["price"]) if data.get("price") else None,
            status=self._map_status(data.get("status", "NEW")),
            filled_quantity=Decimal(data.get("executedQty", "0")),
            exchange_order_id=str(data.get("orderId", "")),
            exchange=self.name,
        )

    async def fetch_positions(self, symbols: list[str] = None) -> list[Position]:
        return []

    async def fetch_balance(self) -> Portfolio:
        data = await self._request("GET", "/api/v3/account", signed=True)
        cash = Decimal("0")
        for bal in data.get("balances", []):
            free = Decimal(bal.get("free", "0"))
            locked = Decimal(bal.get("locked", "0"))
            if bal["asset"] == "USDT":
                cash = free + locked
        return Portfolio(cash=cash, total_equity=cash)

    def _map_status(self, status: str) -> OrderStatus:
        mapping = {
            "NEW": OrderStatus.OPEN,
            "PARTIALLY_FILLED": OrderStatus.PARTIALLY_FILLED,
            "FILLED": OrderStatus.FILLED,
            "CANCELED": OrderStatus.CANCELLED,
            "REJECTED": OrderStatus.REJECTED,
            "EXPIRED": OrderStatus.EXPIRED,
        }
        return mapping.get(status, OrderStatus.PENDING)
