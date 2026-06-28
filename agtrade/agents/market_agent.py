import asyncio
import logging
from typing import Any

from agtrade.core.agent import BaseAgent
from agtrade.exchanges.base import BaseExchange
from agtrade.models.market_data import Ticker, Candle

logger = logging.getLogger(__name__)


class MarketAgent(BaseAgent):
    def __init__(self, exchange: BaseExchange, symbols: list[str], event_bus, config: dict[str, Any] = None):
        super().__init__(name="market_agent", event_bus=event_bus, config=config)
        self.exchange = exchange
        self.symbols = symbols
        self._latest_tickers: dict[str, Ticker] = {}
        self._latest_candles: dict[str, list[Candle]] = {}
        self._interval = config.get("check_interval", 60)

    async def on_start(self):
        await super().on_start()
        self._task = asyncio.create_task(self._poll_loop())

    async def on_event(self, event_type: str, **data):
        if event_type == "config_update":
            if "symbols" in data:
                self.symbols = data["symbols"]
            if "check_interval" in data:
                self._interval = data["check_interval"]

    async def _poll_loop(self):
        while self._running:
            try:
                for symbol in self.symbols:
                    ticker = await self.exchange.fetch_ticker(symbol)
                    candles = await self.exchange.fetch_candles(symbol, interval="1h", limit=50)
                    self._latest_tickers[symbol] = ticker
                    self._latest_candles[symbol] = candles
                    self.emit("market_data", ticker=ticker, candles=candles)
                await asyncio.sleep(self._interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"MarketAgent poll error: {e}")
                await asyncio.sleep(5)

    def get_latest_ticker(self, symbol: str) -> Ticker | None:
        return self._latest_tickers.get(symbol)

    def get_latest_candles(self, symbol: str) -> list[Candle]:
        return self._latest_candles.get(symbol, [])
