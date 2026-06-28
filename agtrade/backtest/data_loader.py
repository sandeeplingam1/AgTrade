import csv
import logging
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Optional

from agtrade.models.market_data import Candle

logger = logging.getLogger(__name__)


class DataLoader:
    @staticmethod
    def from_csv(path: str | Path) -> list[Candle]:
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Data file not found: {path}")
        candles = []
        with open(path) as f:
            reader = csv.DictReader(f)
            for row in reader:
                candles.append(Candle(
                    symbol=row.get("symbol", "UNKNOWN"),
                    open=Decimal(row["open"]),
                    high=Decimal(row["high"]),
                    low=Decimal(row["low"]),
                    close=Decimal(row["close"]),
                    volume=Decimal(row.get("volume", "0")),
                    timestamp=datetime.fromisoformat(row["timestamp"]).replace(tzinfo=timezone.utc)
                    if "Z" not in row.get("timestamp", "")
                    else datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00")),
                ))
        candles.sort(key=lambda c: c.timestamp)
        logger.info(f"Loaded {len(candles)} candles from {path}")
        return candles

    @staticmethod
    def to_csv(candles: list[Candle], path: str | Path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["symbol", "timestamp", "open", "high", "low", "close", "volume"])
            for c in candles:
                writer.writerow([
                    c.symbol, c.timestamp.isoformat(), c.open, c.high, c.low, c.close, c.volume,
                ])
        logger.info(f"Saved {len(candles)} candles to {path}")

    @staticmethod
    def resample(candles: list[Candle], interval_minutes: int) -> list[Candle]:
        if not candles:
            return []
        grouped: dict[datetime, list[Candle]] = {}
        for c in candles:
            ts = c.timestamp.replace(second=0, microsecond=0)
            bucket = ts.timestamp() // (interval_minutes * 60)
            key = datetime.fromtimestamp(bucket * interval_minutes * 60, tz=timezone.utc)
            if key not in grouped:
                grouped[key] = []
            grouped[key].append(c)

        result = []
        for ts in sorted(grouped):
            group = grouped[ts]
            result.append(Candle(
                symbol=candles[0].symbol,
                open=group[0].open,
                high=max(c.high for c in group),
                low=min(c.low for c in group),
                close=group[-1].close,
                volume=sum(c.volume for c in group),
                timestamp=ts,
            ))
        return result

    @staticmethod
    def split_train_test(
        candles: list[Candle], train_pct: float = 0.7
    ) -> tuple[list[Candle], list[Candle]]:
        split = int(len(candles) * train_pct)
        return candles[:split], candles[split:]

    @staticmethod
    def rolling_windows(
        candles: list[Candle], window_size: int, step_size: int
    ):
        i = 0
        while i + window_size <= len(candles):
            yield candles[i : i + window_size]
            i += step_size
