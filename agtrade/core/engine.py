import asyncio
import logging

from agtrade.core.event_bus import EventBus
from agtrade.core.agent import BaseAgent

logger = logging.getLogger(__name__)


class TradingEngine:
    def __init__(self):
        self.event_bus = EventBus()
        self._agents: dict[str, BaseAgent] = {}
        self._running = False

    def register_agent(self, agent: BaseAgent):
        self._agents[agent.name] = agent
        logger.info(f"Registered agent: {agent.name}")

    def get_agent(self, name: str) -> BaseAgent | None:
        return self._agents.get(name)

    async def start(self):
        logger.info("Starting trading engine...")
        self._running = True
        for agent in self._agents.values():
            await agent.start()
        logger.info(f"Trading engine started with {len(self._agents)} agents")

    async def stop(self):
        logger.info("Stopping trading engine...")
        self._running = False
        for agent in reversed(list(self._agents.values())):
            await agent.stop()
        logger.info("Trading engine stopped")

    async def run_forever(self):
        await self.start()
        try:
            while self._running:
                await asyncio.sleep(1)
        except asyncio.CancelledError:
            pass
        finally:
            await self.stop()
