from pathlib import Path
import tempfile
import shutil

from agtrade.data.downloader import HistoricalDownloader


def test_downloader_init():
    with tempfile.TemporaryDirectory() as tmpdir:
        dl = HistoricalDownloader(data_dir=tmpdir)
        assert dl.data_dir.exists()


def test_downloader_csv_roundtrip():
    import asyncio
    from agtrade.backtest.data_loader import DataLoader
    from agtrade.models.market_data import Candle
    from decimal import Decimal
    from datetime import datetime, timezone

    candles = [
        Candle(
            symbol="TEST/USDT",
            open=Decimal("100"),
            high=Decimal("102"),
            low=Decimal("99"),
            close=Decimal("101"),
            volume=Decimal("1000"),
            timestamp=datetime.now(timezone.utc),
        )
    ]

    with tempfile.TemporaryDirectory() as tmpdir:
        filepath = Path(tmpdir) / "test.csv"
        DataLoader.to_csv(candles, filepath)
        loaded = DataLoader.from_csv(filepath)
        assert len(loaded) == 1
        assert loaded[0].symbol == "TEST/USDT"
        assert loaded[0].close == Decimal("101")


def test_downloader_resample():
    from agtrade.backtest.data_loader import DataLoader
    from agtrade.models.market_data import Candle
    from decimal import Decimal
    from datetime import datetime, timezone, timedelta

    candles = [
        Candle(symbol="TEST", open=Decimal("100"), high=Decimal("102"),
               low=Decimal("99"), close=Decimal("101"), volume=Decimal("1000"),
               timestamp=datetime.now(timezone.utc) - timedelta(minutes=i))
        for i in range(60, 0, -1)
    ]
    resampled = DataLoader.resample(candles, 30)
    assert len(resampled) > 0
    assert len(resampled) < len(candles)
