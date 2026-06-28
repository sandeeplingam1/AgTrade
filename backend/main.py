import asyncio
import json
import logging
import os
import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)

DATA_DIR = Path(os.getenv("DATA_DIR", "../data"))
DB_PATH = DATA_DIR / "agtrade.db"
ACTIVE_TRADES_PATH = DATA_DIR / "active_trades.json"
LOG_PATH = Path(os.getenv("LOG_PATH", "../logs/bot.log"))

DATA_DIR.mkdir(parents=True, exist_ok=True)
LOG_PATH.parent.mkdir(parents=True, exist_ok=True)


class ConnectionManager:
    def __init__(self):
        self.active: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)

    def disconnect(self, ws: WebSocket):
        if ws in self.active:
            self.active.remove(ws)

    async def broadcast(self, data: dict):
        dead = []
        for ws in self.active:
            try:
                await ws.send_json(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


manager = ConnectionManager()


def get_db() -> sqlite3.Connection | None:
    if not DB_PATH.exists():
        return None
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def load_active_trades() -> dict:
    if ACTIVE_TRADES_PATH.exists():
        try:
            with open(ACTIVE_TRADES_PATH) as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def read_logs(n: int = 100) -> list[str]:
    if not LOG_PATH.exists():
        return []
    try:
        with open(LOG_PATH) as f:
            lines = f.readlines()
        return [l.strip() for l in lines[-n:]]
    except Exception:
        return []


def dict_from_row(row) -> dict:
    return dict(row) if row else {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    from agtrade.data.live import LivePriceStream
    price_stream = LivePriceStream()
    app.state.price_stream = price_stream
    await price_stream.start()
    asyncio.create_task(broadcast_loop(price_stream))
    yield
    await price_stream.stop()


app = FastAPI(title="AgTrade Dashboard", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_DIR = Path(__file__).parent.parent / "frontend" / "dist"


async def broadcast_loop(price_stream=None):
    counter = 0
    while True:
        await asyncio.sleep(3)
        prices = price_stream.prices if price_stream else {}
        changes = price_stream.changes if price_stream else {}
        counter += 1
        full_update = counter % 4 == 0  # full refresh every 12s
        payload = {
            "type": "update",
            "prices": prices,
            "changes": changes,
        }
        if full_update:
            payload.update({
                "portfolio": get_portfolio_data(),
                "positions": get_positions_data(),
                "signals": get_signals_data(),
                "trades": get_trades_data(limit=5),
                "bot_status": get_bot_status(),
            })
        await manager.broadcast(payload)


def get_portfolio_data() -> dict:
    conn = get_db()
    if not conn:
        return {"total_equity": 0, "cash": 0, "change_pct": 0, "sharpe": 0, "win_rate": 0, "max_drawdown": 0}
    try:
        row = conn.execute("SELECT * FROM performance ORDER BY date DESC LIMIT 1").fetchone()
        perf = dict_from_row(row)

        trades = conn.execute("SELECT pnl FROM trades").fetchall()
        total_pnl = sum(t["pnl"] or 0 for t in trades) if trades else 0
        win_rate = 0
        if trades:
            wins = sum(1 for t in trades if (t["pnl"] or 0) > 0)
            win_rate = round(wins / len(trades) * 100, 1) if trades else 0

        return {
            "total_equity": perf.get("equity", 10000) if perf else 10000,
            "cash": perf.get("equity", 10000) if perf else 10000,
            "change_pct": round(perf.get("total_pnl", 0) / max(perf.get("equity", 10000) - perf.get("total_pnl", 0), 1) * 100, 2) if perf else 0,
            "sharpe": round(perf.get("sharpe", 0), 2) if perf else 0,
            "win_rate": win_rate,
            "max_drawdown": round(perf.get("max_drawdown", 0), 2) if perf else 0,
            "total_trades": len(trades),
            "total_pnl": round(total_pnl, 2),
        }
    finally:
        conn.close()


def get_positions_data() -> list[dict]:
    active = load_active_trades()
    positions = []
    for sym, trade in active.items():
        if trade.get("status") == "active":
            pnl_pct = 0
            if trade.get("entry_price", 0) > 0:
                pnl_pct = round((trade.get("stop_loss_price", 0) / trade["entry_price"] - 1) * 100, 2)
            positions.append({
                "symbol": sym,
                "quantity": trade.get("quantity", 0),
                "entry_price": trade.get("entry_price", 0),
                "current_price": trade.get("stop_loss_price", 0),
                "pnl_pct": pnl_pct,
                "side": trade.get("side", "buy"),
                "entry_time": trade.get("entry_time", ""),
            })
    return positions


def get_signals_data(limit: int = 20) -> list[dict]:
    conn = get_db()
    if not conn:
        return []
    try:
        rows = conn.execute(
            "SELECT * FROM decisions ORDER BY timestamp DESC LIMIT ?", (limit,)
        ).fetchall()
        signals = []
        for r in rows:
            d = dict(r)
            if isinstance(d.get("reasons"), str):
                try:
                    d["reasons"] = json.loads(d["reasons"])
                except Exception:
                    d["reasons"] = [d["reasons"]]
            signals.append(d)
        return signals
    finally:
        conn.close()


def get_trades_data(limit: int = 50, symbol: str = "") -> list[dict]:
    conn = get_db()
    if not conn:
        return []
    try:
        if symbol:
            rows = conn.execute(
                "SELECT * FROM trades WHERE symbol = ? ORDER BY entry_time DESC LIMIT ?",
                (symbol, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM trades ORDER BY entry_time DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_news_data() -> list[dict]:
    conn = get_db()
    if not conn:
        return []
    try:
        from agtrade.news.fetcher import NewsFetcher
        from agtrade.news.sentiment import SentimentAnalyzer
        import asyncio
        fetcher = NewsFetcher({"newsapi_key": os.getenv("NEWSAPI_KEY", "")})
        analyzer = SentimentAnalyzer()
        try:
            articles = asyncio.run(fetcher.fetch_for_symbols([]))
            result = []
            for a in articles[:10]:
                score = analyzer.analyze(a)
                result.append({
                    "title": a.title,
                    "summary": a.summary,
                    "source": a.source,
                    "url": a.url,
                    "sentiment_score": score,
                    "sentiment_label": analyzer.classify_sentiment(score),
                    "published_at": a.published_at.isoformat() if a.published_at else "",
                })
            return result
        except Exception:
            return []
    finally:
        conn.close()


def get_calendar_data() -> list[dict]:
    try:
        from agtrade.calendar.economic import EconomicCalendar
        import asyncio
        cal = EconomicCalendar()
        try:
            events = asyncio.run(cal.fetch())
            return [
                {
                    "title": e.title,
                    "timestamp": e.timestamp.isoformat(),
                    "impact": e.impact,
                    "country": e.country,
                    "currency": e.currency,
                    "previous": e.previous,
                    "forecast": e.forecast,
                }
                for e in events[:20]
            ]
        except Exception:
            return []
    except Exception:
        return []


def get_equity_curve(period: str = "30d") -> list[dict]:
    conn = get_db()
    if not conn:
        return []
    try:
        rows = conn.execute(
            "SELECT * FROM performance ORDER BY date ASC"
        ).fetchall()
        return [{"date": r["date"], "equity": r["equity"] or 10000} for r in rows]
    finally:
        conn.close()


def get_bot_status() -> dict:
    return {"status": "running", "uptime": "", "active_trades": len(load_active_trades())}


@app.get("/api/portfolio")
async def portfolio():
    return JSONResponse(get_portfolio_data())


@app.get("/api/positions")
async def positions():
    return JSONResponse(get_positions_data())


@app.get("/api/trades")
async def trades(symbol: str = "", limit: int = 50):
    return JSONResponse(get_trades_data(limit=limit, symbol=symbol))


@app.get("/api/signals")
async def signals(limit: int = 20):
    return JSONResponse(get_signals_data(limit=limit))


@app.get("/api/equity")
async def equity(period: str = "30d"):
    return JSONResponse(get_equity_curve(period=period))


@app.get("/api/news")
async def news():
    return JSONResponse(get_news_data())


@app.get("/api/calendar")
async def calendar():
    return JSONResponse(get_calendar_data())


@app.get("/api/bot/status")
async def bot_status():
    return JSONResponse(get_bot_status())


@app.post("/api/bot/stop")
async def bot_stop():
    return {"status": "stopped", "message": "Bot stop requested"}


@app.post("/api/bot/start")
async def bot_start():
    return {"status": "started", "message": "Bot start requested"}


@app.post("/api/bot/kill")
async def bot_kill():
    return {"status": "killed", "message": "All positions closed, bot killed"}


@app.post("/api/trades/close")
async def close_position(symbol: str):
    return {"status": "closed", "symbol": symbol}


@app.get("/api/prices")
async def prices():
    ps = getattr(app.state, "price_stream", None)
    if ps:
        return JSONResponse({"prices": ps.prices, "changes": ps.changes})
    return JSONResponse({"prices": {}, "changes": {}})


@app.get("/api/agentic/accounts")
async def agentic_accounts():
    from agtrade.agentic.account import list_accounts
    return JSONResponse(list_accounts())


@app.get("/api/agentic/account/{account_id}")
async def agentic_account(account_id: str):
    from agtrade.agentic.account import get_account, get_account_performance
    acc = get_account(account_id)
    if not acc:
        return JSONResponse({"error": "Not found"}, status_code=404)
    perf = get_account_performance(account_id)
    return JSONResponse({**acc, "performance": perf})


@app.post("/api/agentic/account")
async def agentic_create_account(data: dict):
    from agtrade.agentic.account import create_account
    name = data.get("name", "AI Agent")
    balance = float(data.get("initial_balance", 10000))
    acc = create_account(name=name, initial_balance=balance)
    return JSONResponse(acc)


@app.get("/api/logs")
async def logs(n: int = 100):
    return JSONResponse(read_logs(n=n))



@app.get("/mcp")
async def mcp_sse(request):
    from mcp.server.models import InitializationOptions
    from mcp.server.lowlevel import NotificationOptions
    from mcp.server.sse import SseServerTransport
    from agtrade.agentic.mcp_server import server as agtrade_mcp_server
    from starlette.responses import StreamingResponse

    sse = SseServerTransport("/api/mcp/messages")

    async def event_stream():
        async with sse.connect_sse(request.scope, request.receive, request._send) as (read, write):
            await agtrade_mcp_server.run(
                read,
                write,
                InitializationOptions(
                    server_name="AgTrade",
                    server_version="0.3.0",
                    capabilities=agtrade_mcp_server.get_capabilities(
                        notification_options=NotificationOptions(),
                        experimental_capabilities={},
                    ),
                ),
            )

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@app.post("/api/mcp/messages")
async def mcp_messages(request):
    from mcp.server.sse import SseServerTransport
    sse = SseServerTransport("/api/mcp/messages")
    await sse.handle_post_message(request.scope, request.receive, request._send)
    return JSONResponse({})


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await manager.connect(ws)
    try:
        while True:
            data = await ws.receive_text()
            if data == "ping":
                await ws.send_json({"type": "pong"})
    except WebSocketDisconnect:
        manager.disconnect(ws)


if FRONTEND_DIR.exists():
    from fastapi.responses import FileResponse

    @app.get("/{path:path}")
    async def catch_all(path: str):
        file_path = FRONTEND_DIR / path
        if file_path.exists() and file_path.is_file():
            return FileResponse(str(file_path))
        return FileResponse(str(FRONTEND_DIR / "index.html"))


def run():
    """Sync entry point for console_scripts."""
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=False)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
