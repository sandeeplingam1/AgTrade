import logging
from decimal import Decimal
from typing import Any

from agtrade.core.agent import BaseAgent
from agtrade.exchanges.base import BaseExchange
from agtrade.models.position import Portfolio, Position

logger = logging.getLogger(__name__)


class PortfolioAgent(BaseAgent):
    def __init__(self, exchange: BaseExchange, event_bus, config: dict[str, Any] = None):
        super().__init__(name="portfolio_agent", event_bus=event_bus, config=config)
        self.exchange = exchange
        self.portfolio = Portfolio()

    async def on_start(self):
        await super().on_start()
        await self._refresh()

    async def on_event(self, event_type: str, **data):
        if event_type == "order_filled":
            await self._refresh()

    async def _refresh(self):
        try:
            portfolio = await self.exchange.fetch_balance()
            positions = await self.exchange.fetch_positions()
            self.portfolio = portfolio
            for pos in positions:
                self.portfolio.positions[pos.symbol] = pos
            self.portfolio.total_unrealized_pnl = sum(
                p.unrealized_pnl for p in positions
            )
            self.portfolio.total_realized_pnl = sum(
                p.realized_pnl for p in positions
            )
            self.emit("portfolio_update", portfolio=self.portfolio)
        except Exception as e:
            logger.error(f"PortfolioAgent refresh error: {e}")

    def get_portfolio(self) -> Portfolio:
        return self.portfolio
