import tempfile
from pathlib import Path

from agtrade.database.store import TradeDB


def test_trade_db_init():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    db = TradeDB(db_path=db_path)
    assert db.db_path.exists()


def test_save_and_retrieve_trade():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    db = TradeDB(db_path=db_path)

    trade = {
        "id": "test_1",
        "symbol": "BTC/USDT",
        "side": "buy",
        "entry_price": 50000.0,
        "exit_price": 55000.0,
        "quantity": 1.0,
        "entry_time": "2024-01-01T00:00:00",
        "exit_time": "2024-01-02T00:00:00",
        "pnl": 5000.0,
        "pnl_pct": 10.0,
        "exit_reason": "take_profit",
    }
    db.save_trade(trade)
    trades = db.get_recent_trades(limit=10)
    assert len(trades) == 1
    assert trades[0]["symbol"] == "BTC/USDT"
    assert trades[0]["pnl"] == 5000.0
    db.close()

    Path(db_path).unlink(missing_ok=True)


def test_save_and_retrieve_decision():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    db = TradeDB(db_path=db_path)
    db.save_decision("BTC/USDT", "buy", 0.8, "trending", 0.5, ["ma_crossover", "sentiment"])
    decisions = db.get_decisions(symbol="BTC/USDT")
    assert len(decisions) >= 1
    db.close()

    Path(db_path).unlink(missing_ok=True)


def test_performance_snapshot():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    db = TradeDB(db_path=db_path)
    db.save_performance_snapshot("2024-01-01", 1000.0, 60.0, 1.5, 10.0, 50, 11000.0)
    history = db.get_performance_history(days=30)
    assert len(history) >= 1
    db.close()

    Path(db_path).unlink(missing_ok=True)
