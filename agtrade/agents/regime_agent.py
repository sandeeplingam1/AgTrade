import asyncio
import logging
from typing import Any

from agtrade.core.agent import BaseAgent
from agtrade.analysis.regime import MarketRegime
from agtrade.models.market_data import Candle

logger = logging.getLogger(__name__)


class RegimeAgent(BaseAgent):
    def __init__(self, event_bus, config: dict[str, Any] = None):
        super().__init__(name="regime_agent", event_bus=event_bus, config=config)
        self._regimes: dict[str, str] = {}
        self._directions: dict[str, str] = {}
        self._volatilities: dict[str, str] = {}

    async def on_start(self):
        await super().on_start()
        self.event_bus.subscribe("market_data", self._on_market_data)

    async def on_event(self, event_type: str, **data):
        pass

    async def _on_market_data(self, **data):
        candles: list[Candle] | None = data.get("candles")
        if not candles:
            return
        symbol = candles[0].symbol
        self._regimes[symbol] = MarketRegime.detect(candles)
        self._directions[symbol] = MarketRegime.trend_direction(candles)
        self._volatilities[symbol] = MarketRegime.volatility_level(candles)
        self.emit("regime_update", symbol=symbol, regime=self._regimes[symbol],
                  direction=self._directions[symbol], volatility=self._volatilities[symbol])
        logger.debug(f"Regime[{symbol}]: {self._regimes[symbol]}, {self._directions[symbol]}, vol={self._volatilities[symbol]}")

    def get_regime(self, symbol: str) -> str:
        return self._regimes.get(symbol, "ranging")

    def get_direction(self, symbol: str) -> str:
        return self._directions.get(symbol, "neutral")

    def get_volatility(self, symbol: str) -> str:
        return self._volatilities.get(symbol, "normal")
