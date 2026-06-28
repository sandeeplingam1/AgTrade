import json
import logging
import sqlite3
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


class TradeDB:
    def __init__(self, db_path: str | Path = "data/agtrade.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn: sqlite3.Connection | None = None
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        if self._conn is None:
            self._conn = sqlite3.connect(str(self.db_path))
            self._conn.row_factory = sqlite3.Row
        return self._conn

    def _init_db(self):
        conn = self._connect()
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS trades (
                id TEXT PRIMARY KEY,
                symbol TEXT NOT NULL,
                side TEXT NOT NULL,
                entry_price REAL,
                exit_price REAL,
                quantity REAL,
                entry_time TEXT,
                exit_time TEXT,
                pnl REAL,
                pnl_pct REAL,
                exit_reason TEXT,
                strategy TEXT,
                regime TEXT,
                sentiment REAL,
                confidence REAL,
                created_at TEXT DEFAULT (datetime('now'))
            );
            CREATE TABLE IF NOT EXISTS candles (
                symbol TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                open REAL,
                high REAL,
                low REAL,
                close REAL,
                volume REAL,
                PRIMARY KEY (symbol, timestamp)
            );
            CREATE TABLE IF NOT EXISTS decisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                action TEXT NOT NULL,
                confidence REAL,
                regime TEXT,
                sentiment REAL,
                reasons TEXT,
                strategy_weights TEXT
            );
            CREATE TABLE IF NOT EXISTS performance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                total_pnl REAL,
                win_rate REAL,
                sharpe REAL,
                max_drawdown REAL,
                trade_count INTEGER,
                equity REAL,
                UNIQUE(date)
            );
            CREATE INDEX IF NOT EXISTS idx_trades_symbol ON trades(symbol);
            CREATE INDEX IF NOT EXISTS idx_trades_entry ON trades(entry_time);
            CREATE INDEX IF NOT EXISTS idx_candles_symbol ON candles(symbol, timestamp);
            CREATE INDEX IF NOT EXISTS idx_decisions ON decisions(symbol, timestamp);
        """)
        conn.commit()

    def save_trade(self, trade: dict[str, Any]):
        conn = self._connect()
        conn.execute(
            """INSERT OR REPLACE INTO trades
               (id, symbol, side, entry_price, exit_price, quantity,
                entry_time, exit_time, pnl, pnl_pct, exit_reason,
                strategy, regime, sentiment, confidence)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                trade.get("id", ""),
                trade.get("symbol", ""),
                trade.get("side", ""),
                trade.get("entry_price"),
                trade.get("exit_price"),
                trade.get("quantity"),
                trade.get("entry_time"),
                trade.get("exit_time"),
                trade.get("pnl"),
                trade.get("pnl_pct"),
                trade.get("exit_reason"),
                trade.get("strategy"),
                trade.get("regime"),
                trade.get("sentiment"),
                trade.get("confidence"),
            ),
        )
        conn.commit()

    def save_candle(self, candle):
        conn = self._connect()
        conn.execute(
            """INSERT OR REPLACE INTO candles
               (symbol, timestamp, open, high, low, close, volume)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                candle.symbol,
                candle.timestamp.isoformat(),
                float(candle.open),
                float(candle.high),
                float(candle.low),
                float(candle.close),
                float(candle.volume),
            ),
        )
        conn.commit()

    def save_decision(self, symbol: str, action: str, confidence: float,
                      regime: str = "", sentiment: float = 0.0,
                      reasons: list[str] = None, strategy_weights: dict = None):
        conn = self._connect()
        conn.execute(
            """INSERT INTO decisions
               (symbol, timestamp, action, confidence, regime, sentiment, reasons, strategy_weights)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                symbol,
                datetime.now(timezone.utc).isoformat(),
                action,
                confidence,
                regime,
                sentiment,
                json.dumps(reasons or []),
                json.dumps(strategy_weights or {}),
            ),
        )
        conn.commit()

    def save_performance_snapshot(self, date: str, total_pnl: float, win_rate: float,
                                  sharpe: float, max_drawdown: float,
                                  trade_count: int, equity: float):
        conn = self._connect()
        conn.execute(
            """INSERT OR REPLACE INTO performance
               (date, total_pnl, win_rate, sharpe, max_drawdown, trade_count, equity)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (date, total_pnl, win_rate, sharpe, max_drawdown, trade_count, equity),
        )
        conn.commit()

    def get_recent_trades(self, limit: int = 50) -> list[dict]:
        conn = self._connect()
        rows = conn.execute(
            "SELECT * FROM trades ORDER BY entry_time DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]

    def get_performance_history(self, days: int = 30) -> list[dict]:
        conn = self._connect()
        rows = conn.execute(
            "SELECT * FROM performance ORDER BY date DESC LIMIT ?", (days,)
        ).fetchall()
        return [dict(r) for r in rows]

    def get_decisions(self, symbol: str = "", limit: int = 100) -> list[dict]:
        conn = self._connect()
        if symbol:
            rows = conn.execute(
                "SELECT * FROM decisions WHERE symbol = ? ORDER BY timestamp DESC LIMIT ?",
                (symbol, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM decisions ORDER BY timestamp DESC LIMIT ?", (limit,)
            ).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            if isinstance(d.get("reasons"), str):
                try:
                    d["reasons"] = json.loads(d["reasons"])
                except (json.JSONDecodeError, TypeError):
                    pass
            if isinstance(d.get("strategy_weights"), str):
                try:
                    d["strategy_weights"] = json.loads(d["strategy_weights"])
                except (json.JSONDecodeError, TypeError):
                    pass
            result.append(d)
        return result

    def close(self):
        if self._conn:
            self._conn.close()
            self._conn = None
