import asyncio
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

HIGH_IMPACT_KEYWORDS = [
    "FOMC", "fed funds", "interest rate", "federal reserve", "non-farm",
    "nonfarm", "employment", "CPI", "consumer price", "PPI", "producer price",
    "GDP", "gross domestic", "initial jobless", "continuing jobless",
    "retail sales", "ISM manufacturing", "ISM services", "ISM non-manufacturing",
    "consumer sentiment", "Michigan", "existing home sales", "new home sales",
    "durable goods", "factory orders", "industrial production",
    "trade balance", "current account", "TIC data", "treasury",
    "government budget", "inflation", "core inflation", "PCE", "core PCE",
    "unemployment rate", "average hourly earnings", "labor force",
    "philadelphia fed", "empire state", "chicago PMI", "Dallas fed",
    "richmond fed", "kansas city fed", "Fed speech", "central bank",
    "ECB", "BOE", "BOJ", "PBOC", "SNB", "RBA", "RBNZ", "BOC",
]

MEDIUM_IMPACT_KEYWORDS = [
    "housing starts", "building permits", "wholesale inventories",
    "business inventories", "job openings", "JOLTS", "quits rate",
    "import price", "export price", "productivity", "unit labor costs",
    "current account", "consumer credit", "personal income", "personal spending",
    "factory orders ex", "construction spending", "MBA mortgage",
    "EIA petroleum", "EIA gas", "jobless claims", "4-week moving",
    "treasury auction", "fed balance sheet", "money supply",
    "consumer confidence", "conference board", "NFIB",
]

ASSET_KEYWORDS = {
    "BTC": ["bitcoin", "crypto", "blockchain", "SEC", "stablecoin"],
    "ETH": ["ethereum", "eth", "defi", "smart contract", "POS", "stake"],
    "AAPL": ["apple", "aapl", "iphone"],
    "TSLA": ["tesla", "tsla", "elon"],
    "SPY": ["spy", "s&p", "spx", "index"],
    "QQQ": ["qqq", "nasdaq", "tech"],
    "GLD": ["gold", "xau", "precious", "commodity"],
    "USO": ["crude", "oil", "wti", "brent", "energy"],
}


@dataclass
class EconomicEvent:
    title: str
    timestamp: datetime
    impact: str
    country: str = ""
    previous: Optional[str] = None
    forecast: Optional[str] = None
    actual: Optional[str] = None
    currency: str = ""
    description: str = ""

    @property
    def is_high_impact(self) -> bool:
        return self.impact == "high"

    @property
    def is_past(self) -> bool:
        return datetime.now(timezone.utc) > self.timestamp

    @property
    def time_until(self) -> timedelta:
        return self.timestamp - datetime.now(timezone.utc)

    def affects_symbol(self, symbol: str) -> bool:
        keywords = ASSET_KEYWORDS.get(symbol, [])
        text = f"{self.title} {self.description}".lower()
        return any(kw.lower() in text for kw in keywords)


class EconomicCalendar:
    def __init__(self):
        self._events: list[EconomicEvent] = []
        self._last_fetch: datetime | None = None

    async def fetch(self) -> list[EconomicEvent]:
        self._events = await self._fetch_forexfactory()
        if not self._events:
            self._events = await self._fetch_fallback()
        self._events.sort(key=lambda e: e.timestamp)
        self._last_fetch = datetime.now(timezone.utc)
        high_impact = sum(1 for e in self._events if e.is_high_impact)
        logger.info(f"Economic calendar: {len(self._events)} events ({high_impact} high impact)")
        return self._events

    async def _fetch_forexfactory(self) -> list[EconomicEvent]:
        try:
            today = datetime.now(timezone.utc).strftime("%b%d.%Y").lower()
            url = f"https://www.forexfactory.com/calendar?day={today}"
            async with httpx.AsyncClient(timeout=12, follow_redirects=True) as client:
                resp = await client.get(url, headers={
                    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
                })
                resp.raise_for_status()

            events = []
            for match in re.finditer(
                r'class="calendar__row.*?data-event-date="([^"]*)".*?'
                r'class="calendar__impact.*?title="([^"]*)"',
                resp.text, re.DOTALL
            ):
                pass

            soup_text = resp.text
            rows = re.findall(
                r'<tr[^>]*class="calendar__row[^"]*"[^>]*>(.*?)</tr>',
                soup_text, re.DOTALL
            )

            for row in rows:
                impact_match = re.search(r'class="calendar__impact-icon[^"]*"[^>]*title="([^"]*)"', row)
                impact = (impact_match.group(1).strip().lower() if impact_match else "low")
                if "high" in impact:
                    impact = "high"
                elif "medium" in impact:
                    impact = "medium"
                else:
                    impact = "low"

                time_match = re.search(r'class="calendar__time"[^>]*>([^<]*)<', row)
                time_str = time_match.group(1).strip() if time_match else ""

                title_match = re.search(r'class="calendar__event-title"[^>]*>([^<]*)<', row)
                title = title_match.group(1).strip() if title_match else ""

                currency_match = re.search(r'class="calendar__currency"[^>]*>([^<]*)<', row)
                currency = currency_match.group(1).strip() if currency_match else ""

                country_match = re.search(r'class="calendar__country"[^>]*>([^<]*)<', row)
                country = country_match.group(1).strip() if country_match else ""

                previous_match = re.search(
                    r'class="calendar__previous[^"]*"[^>]*>\s*<span[^>]*>([^<]*)</span>', row
                )
                previous = previous_match.group(1).strip() if previous_match else None

                forecast_match = re.search(
                    r'class="calendar__forecast[^"]*"[^>]*>\s*<span[^>]*>([^<]*)</span>', row
                )
                forecast = forecast_match.group(1).strip() if forecast_match else None

                if title and time_str:
                    try:
                        event_time = datetime.strptime(time_str, "%I:%M%p")
                        event_dt = datetime.now(timezone.utc).replace(
                            hour=event_time.hour, minute=event_time.minute,
                            second=0, microsecond=0,
                        )
                    except ValueError:
                        event_dt = datetime.now(timezone.utc)

                    events.append(EconomicEvent(
                        title=title,
                        timestamp=event_dt,
                        impact=impact,
                        country=country,
                        previous=previous,
                        forecast=forecast,
                        currency=currency,
                    ))

            return events

        except Exception as e:
            logger.warning(f"ForexFactory fetch failed: {e}")
            return await self._fetch_fallback()

    async def _fetch_fallback(self) -> list[EconomicEvent]:
        fallback_events = [
            EconomicEvent(
                title="FOMC Interest Rate Decision",
                timestamp=datetime.now(timezone.utc).replace(day=14, hour=14, minute=0),
                impact="high",
                country="United States",
                currency="USD",
                description="Federal Reserve interest rate decision",
            ),
            EconomicEvent(
                title="Non-Farm Employment Change",
                timestamp=datetime.now(timezone.utc).replace(day=7, hour=8, minute=30),
                impact="high",
                country="United States",
                currency="USD",
                description="Monthly employment data",
            ),
            EconomicEvent(
                title="CPI Data (YoY)",
                timestamp=datetime.now(timezone.utc).replace(day=13, hour=8, minute=30),
                impact="high",
                country="United States",
                currency="USD",
                description="Consumer Price Index year-over-year",
            ),
            EconomicEvent(
                title="GDP Growth Rate (QoQ)",
                timestamp=datetime.now(timezone.utc).replace(day=25, hour=8, minute=30),
                impact="high",
                country="United States",
                currency="USD",
                description="Gross Domestic Product quarterly",
            ),
            EconomicEvent(
                title="Initial Jobless Claims",
                timestamp=datetime.now(timezone.utc).replace(hour=8, minute=30),
                impact="high",
                country="United States",
                currency="USD",
                description="Weekly jobless claims",
            ),
        ]
        logger.info("Using fallback calendar events")
        return fallback_events

    def get_upcoming(self, hours: int = 24) -> list[EconomicEvent]:
        now = datetime.now(timezone.utc)
        cutoff = now + timedelta(hours=hours)
        return [e for e in self._events if now <= e.timestamp <= cutoff]

    def get_upcoming_high_impact(self, hours: int = 48) -> list[EconomicEvent]:
        return [e for e in self.get_upcoming(hours) if e.is_high_impact]

    def should_hold_before_event(self, symbol: str, minutes_before: int = 30) -> bool:
        for event in self.get_upcoming(hours=2):
            if event.is_high_impact and (
                event.affects_symbol(symbol) or event.currency == "USD"
            ):
                mins_until = event.time_until.total_seconds() / 60
                if 0 < mins_until <= minutes_before:
                    return True
        return False
