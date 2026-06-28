import asyncio
from collections import defaultdict
from typing import Any, Callable, Coroutine

Handler = Callable[..., Coroutine[Any, Any, None]]


class EventBus:
    def __init__(self):
        self._subscribers: dict[str, list[Handler]] = defaultdict(list)

    def subscribe(self, event_type: str, handler: Handler):
        self._subscribers[event_type].append(handler)

    def unsubscribe(self, event_type: str, handler: Handler):
        if handler in self._subscribers[event_type]:
            self._subscribers[event_type].remove(handler)

    async def publish(self, event_type: str, **data):
        handlers = self._subscribers.get(event_type, [])
        results = []
        for handler in handlers:
            results.append(handler(**data))
        if results:
            await asyncio.gather(*results, return_exceptions=True)
