import pytest
from agtrade.core.event_bus import EventBus


@pytest.mark.asyncio
async def test_publish_subscribe():
    bus = EventBus()
    received = []

    async def handler(**data):
        received.append(data["value"])

    bus.subscribe("test_event", handler)
    await bus.publish("test_event", value=42)
    assert received == [42]


@pytest.mark.asyncio
async def test_unsubscribe():
    bus = EventBus()
    received = []

    async def handler(**data):
        received.append(data["value"])

    bus.subscribe("test_event", handler)
    await bus.publish("test_event", value=1)
    bus.unsubscribe("test_event", handler)
    await bus.publish("test_event", value=2)
    assert received == [1]


@pytest.mark.asyncio
async def test_multiple_handlers():
    bus = EventBus()
    results = []

    async def h1(**data):
        results.append("h1")

    async def h2(**data):
        results.append("h2")

    bus.subscribe("evt", h1)
    bus.subscribe("evt", h2)
    await bus.publish("evt")
    assert "h1" in results
    assert "h2" in results
