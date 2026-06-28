import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Any

from agtrade.core.event_bus import EventBus

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    def __init__(self, name: str, event_bus: EventBus, config: dict[str, Any] = None):
        self.name = name
        self.event_bus = event_bus
        self.config = config or {}
        self._running = False
        self._task: asyncio.Task | None = None

    @abstractmethod
    async def on_event(self, event_type: str, **data):
        ...

    async def on_start(self):
        logger.info(f"Agent '{self.name}' started")

    async def on_stop(self):
        logger.info(f"Agent '{self.name}' stopped")

    async def start(self):
        self._running = True
        await self.on_start()

    async def stop(self):
        self._running = False
        await self.on_stop()
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    def emit(self, event_type: str, **data):
        asyncio.ensure_future(self.event_bus.publish(event_type, **data))
