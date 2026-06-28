import asyncio
import logging
from typing import Any

from agtrade.core.agent import BaseAgent
from agtrade.calendar.economic import EconomicCalendar, EconomicEvent

logger = logging.getLogger(__name__)


class CalendarAgent(BaseAgent):
    def __init__(self, event_bus, symbols: list[str], config: dict[str, Any] = None):
        super().__init__(name="calendar_agent", event_bus=event_bus, config=config)
        self.calendar = EconomicCalendar()
        self.symbols = symbols
        self._upcoming_high_impact: list[EconomicEvent] = []
        self._check_interval = 3600
        self._hold_before_minutes = int(config.get("hold_before_event_minutes", 30))
        self._hold_after_minutes = int(config.get("hold_after_event_minutes", 15))
        self._on_hold_until: dict[str, float] = {}

    async def on_start(self):
        await super().on_start()
        self.event_bus.subscribe("signal", self._on_signal)
        self._task = asyncio.create_task(self._calendar_loop())

    async def on_event(self, event_type: str, **data):
        pass

    async def _calendar_loop(self):
        await self.calendar.fetch()
        while self._running:
            try:
                high_impact = self.calendar.get_upcoming_high_impact(hours=48)
                if high_impact:
                    self._upcoming_high_impact = high_impact
                    for event in high_impact:
                        for symbol in self.symbols:
                            if event.affects_symbol(symbol):
                                mins_until = event.time_until.total_seconds() / 60
                                if 0 < mins_until <= self._hold_before_minutes:
                                    hold_until = event.timestamp.timestamp() + self._hold_after_minutes * 60
                                    self._on_hold_until[symbol] = hold_until
                                    logger.warning(
                                        f"HOLDING {symbol} for {event.title} "
                                        f"({mins_until:.0f} min until event)"
                                    )
                                    self.emit("risk_alert",
                                              risk_type="economic_event",
                                              message=f"Holding {symbol} for {event.title}")

                    self.emit("calendar_update", events=self._upcoming_high_impact)

                await asyncio.sleep(self._check_interval)
                await self.calendar.fetch()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"CalendarAgent error: {e}")
                await asyncio.sleep(60)

    async def _on_signal(self, **data):
        symbol = data.get("symbol", "")
        now = asyncio.get_event_loop().time()
        hold_until = self._on_hold_until.get(symbol, 0)
        if now < hold_until:
            self.emit("risk_block", symbol=symbol,
                      reason=f"Holding for economic event ({int(hold_until - now)}s remaining)")
            return
        elif hold_until > 0 and now >= hold_until:
            del self._on_hold_until[symbol]
            logger.info(f"Release hold on {symbol} after economic event")

    def is_on_hold(self, symbol: str) -> bool:
        now = asyncio.get_event_loop().time()
        return now < self._on_hold_until.get(symbol, 0)

    def get_upcoming_events(self) -> list[EconomicEvent]:
        return self._upcoming_high_impact
