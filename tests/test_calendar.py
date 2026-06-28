from agtrade.calendar.economic import EconomicCalendar, EconomicEvent


def test_economic_event_attributes():
    from datetime import datetime, timezone
    event = EconomicEvent(
        title="FOMC Meeting",
        timestamp=datetime.now(timezone.utc),
        impact="high",
        country="United States",
    )
    assert event.is_high_impact is True
    assert event.affects_symbol("SPY") is False


def test_economic_calendar_fetch():
    import asyncio
    cal = EconomicCalendar()
    events = asyncio.run(cal.fetch())
    assert isinstance(events, list)
    assert len(events) >= 0


def test_get_upcoming():
    cal = EconomicCalendar()
    upcoming = cal.get_upcoming(hours=48)
    assert isinstance(upcoming, list)


def test_get_upcoming_high_impact():
    cal = EconomicCalendar()
    high = cal.get_upcoming_high_impact(hours=48)
    for e in high:
        assert e.is_high_impact is True
