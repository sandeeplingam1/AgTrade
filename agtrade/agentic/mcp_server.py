"""MCP server for AgTrade — lets AI agents (Claude, GPT-4o, etc.) trade via sandbox accounts.

Run in stdio mode (for direct AI agent connection):
    python -m agtrade.agentic.mcp_server

Or connect to the SSE endpoint at /mcp from the dashboard.
"""

from __future__ import annotations

import asyncio
import json
import logging
import sys
from decimal import Decimal

from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.types import (
    CallToolResult,
    ListToolsResult,
    TextContent,
    Tool,
)

logger = logging.getLogger(__name__)

server = Server("AgTrade", version="0.3.0")


TOOLS = [
    Tool(
        name="get_prices",
        description="Get current live prices for cryptocurrency symbols",
        inputSchema={
            "type": "object",
            "properties": {
                "symbols": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Symbols like BTC/USDT, ETH/USDT (default: BTC/USDT, ETH/USDT)",
                }
            },
        },
    ),
    Tool(
        name="get_portfolio_summary",
        description="Get portfolio performance summary (equity, P&L, win rate, Sharpe)",
        inputSchema={
            "type": "object",
            "properties": {},
        },
    ),
    Tool(
        name="get_positions",
        description="Get current open positions",
        inputSchema={
            "type": "object",
            "properties": {},
        },
    ),
    Tool(
        name="get_trade_history",
        description="Get recent closed trades",
        inputSchema={
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "description": "Number of trades to return (default 20)",
                }
            },
        },
    ),
    Tool(
        name="analyze_portfolio",
        description="Analyze portfolio for concentration risk, sector exposure, and diversification",
        inputSchema={
            "type": "object",
            "properties": {},
        },
    ),
    Tool(
        name="create_agentic_account",
        description="Create a new sandbox trading account for an AI agent (pre-funded, isolated)",
        inputSchema={
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name for this agent account (default: AI Agent)",
                },
                "initial_balance": {
                    "type": "number",
                    "description": "Starting balance in USD (default: 10000)",
                },
            },
            "required": [],
        },
    ),
    Tool(
        name="get_account_balance",
        description="Check an agentic account balance and performance",
        inputSchema={
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID from create_agentic_account",
                }
            },
            "required": ["account_id"],
        },
    ),
    Tool(
        name="execute_trade",
        description="Execute a trade in an agentic sandbox account",
        inputSchema={
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID from create_agentic_account",
                },
                "symbol": {
                    "type": "string",
                    "description": "Trading symbol (e.g., BTC/USDT)",
                },
                "side": {
                    "type": "string",
                    "enum": ["buy", "sell"],
                    "description": "Buy or sell",
                },
                "quantity": {
                    "type": "number",
                    "description": "Quantity to buy/sell",
                },
                "price": {
                    "type": "number",
                    "description": "Price per unit (leave empty to use live market price)",
                },
            },
            "required": ["account_id", "symbol", "side", "quantity"],
        },
    ),
    Tool(
        name="list_agentic_accounts",
        description="List all agentic sandbox accounts",
        inputSchema={
            "type": "object",
            "properties": {},
        },
    ),
]


@server.list_tools()
async def list_tools() -> list[Tool]:
    return TOOLS


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> CallToolResult:
    handlers = {
        "get_prices": _get_prices,
        "get_portfolio_summary": _get_portfolio_summary,
        "get_positions": _get_positions,
        "get_trade_history": _get_trade_history,
        "analyze_portfolio": _analyze_portfolio,
        "create_agentic_account": _create_agentic_account,
        "get_account_balance": _get_account_balance,
        "execute_trade": _execute_trade,
        "list_agentic_accounts": _list_agentic_accounts,
    }
    handler = handlers.get(name)
    if not handler:
        return CallToolResult(
            content=[TextContent(type="text", text=f"Unknown tool: {name}")],
            isError=True,
        )
    try:
        result = await handler(arguments)
        return CallToolResult(
            content=[TextContent(type="text", text=json.dumps(result, indent=2))],
        )
    except Exception as e:
        return CallToolResult(
            content=[TextContent(type="text", text=f"Error: {e}")],
            isError=True,
        )


async def _get_prices(args: dict) -> dict:
    symbols = args.get("symbols", ["BTC/USDT", "ETH/USDT"])
    result = {}
    try:
        import httpx
        headers = {"User-Agent": "Mozilla/5.0"}
        for sym in symbols[:5]:
            product = sym.replace("/", "-").replace("USDT", "USD")
            r = httpx.get(
                f"https://query1.finance.yahoo.com/v8/finance/chart/{product}?range=1d&interval=1h",
                headers=headers, timeout=10,
            )
            data = r.json()
            quote = data["chart"]["result"][0]["meta"]["regularMarketPrice"]
            prev = data["chart"]["result"][0]["meta"].get("previousClose", quote)
            change_pct = round((quote - prev) / prev * 100, 2)
            result[sym] = {"price": quote, "change_24h_pct": change_pct}
    except Exception as e:
        return {"error": str(e), "prices": {}}
    return {"prices": result}


async def _get_portfolio_summary(args: dict) -> dict:
    import sqlite3
    from pathlib import Path
    db = Path("data/agtrade.db")
    if not db.exists():
        return {"error": "No database found — run a backtest or start the bot first"}
    conn = sqlite3.connect(str(db))
    conn.row_factory = sqlite3.Row
    perf = conn.execute("SELECT * FROM performance ORDER BY date DESC LIMIT 1").fetchone()
    trades = conn.execute("SELECT pnl FROM trades").fetchall()
    conn.close()
    if perf:
        pnl = sum(t["pnl"] or 0 for t in trades) if trades else 0
        return {
            "equity": perf["equity"],
            "total_pnl": round(pnl, 2),
            "win_rate": perf["win_rate"],
            "sharpe": perf["sharpe"],
            "max_drawdown": perf["max_drawdown"],
            "total_trades": len(trades),
        }
    return {"equity": 10000, "total_pnl": 0, "total_trades": 0}


async def _get_positions(args: dict) -> dict:
    positions = _get_db_positions()
    positions += _get_active_file_positions()
    return {"positions": positions}


def _get_active_file_positions() -> list[dict]:
    import json
    from pathlib import Path
    path = Path("data/active_trades.json")
    if not path.exists():
        return []
    try:
        active = json.loads(path.read_text())
        result = []
        for sym, trade in active.items():
            if trade.get("status") == "active":
                result.append({
                    "symbol": sym,
                    "side": trade.get("side", "buy"),
                    "quantity": trade.get("quantity", 0),
                    "entry_price": trade.get("entry_price", 0),
                    "current_price": trade.get("stop_loss_price", 0),
                })
        return result
    except Exception:
        return []


def _get_db_positions() -> list[dict]:
    import sqlite3
    from pathlib import Path
    db = Path("data/agtrade.db")
    if not db.exists():
        return []
    conn = sqlite3.connect(str(db))
    positions = []
    try:
        rows = conn.execute(
            "SELECT symbol, side, entry_price, quantity FROM trades WHERE status = 'open'"
        ).fetchall()
        for r in rows:
            positions.append(dict(r))
    except Exception:
        pass
    conn.close()
    return positions


async def _get_trade_history(args: dict) -> dict:
    limit = args.get("limit", 20)
    import sqlite3
    from pathlib import Path
    db = Path("data/agtrade.db")
    if not db.exists():
        return {"trades": []}
    conn = sqlite3.connect(str(db))
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT * FROM trades ORDER BY entry_time DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return {"trades": [dict(r) for r in rows]}


async def _analyze_portfolio(args: dict) -> dict:
    import sqlite3
    from pathlib import Path
    db = Path("data/agtrade.db")
    analysis = {"concentration_risk": "low", "positions_count": 0, "largest_position_pct": 0, "recommendations": []}
    if not db.exists():
        return analysis
    conn = sqlite3.connect(str(db))
    try:
        rows = conn.execute("SELECT symbol, quantity, entry_price FROM trades WHERE status = 'open'").fetchall()
        analysis["positions_count"] = len(rows)
        if rows:
            total_exposure = sum(r[1] * r[2] for r in rows)
            for r in rows:
                exposure_pct = round((r[1] * r[2]) / total_exposure * 100, 1) if total_exposure else 0
                if exposure_pct > 40:
                    analysis["concentration_risk"] = "high"
                    analysis["recommendations"].append(f"Position in {r[0]} is {exposure_pct}% of portfolio — consider diversifying")
            analysis["largest_position_pct"] = max(
                (round((r[1] * r[2]) / total_exposure * 100, 1) for r in rows),
                default=0,
            )
    except Exception:
        pass
    conn.close()
    return analysis


async def _create_agentic_account(args: dict) -> dict:
    from agtrade.agentic.account import create_account
    name = args.get("name", "AI Agent")
    balance = args.get("initial_balance", 10000.0)
    account = create_account(name=name, initial_balance=balance)
    return {
        "account_id": account["id"],
        "name": account["name"],
        "balance": account["balance"],
        "initial_balance": account["initial_balance"],
        "created_at": account["created_at"],
        "message": f"Agentic account '{name}' created with ${balance:,.2f}. Use the account_id to trade.",
    }


async def _get_account_balance(args: dict) -> dict:
    from agtrade.agentic.account import get_account, get_account_performance
    aid = args["account_id"]
    account = get_account(aid)
    if not account:
        return {"error": f"Account {aid} not found"}
    perf = get_account_performance(aid)
    return {
        "account_id": aid,
        "name": account["name"],
        "balance": account["balance"],
        "initial_balance": account["initial_balance"],
        "open_positions": len(account.get("positions", {})),
        "performance": perf,
    }


async def _execute_trade(args: dict) -> dict:
    from agtrade.agentic.account import record_trade

    aid = args["account_id"]
    symbol = args["symbol"]
    side = args["side"]
    quantity = args["quantity"]
    price = args.get("price")

    if not price:
        import httpx
        headers = {"User-Agent": "Mozilla/5.0"}
        product = symbol.replace("/", "-").replace("USDT", "USD")
        r = httpx.get(
            f"https://query1.finance.yahoo.com/v8/finance/chart/{product}?range=1d&interval=1h",
            headers=headers, timeout=10,
        )
        data = r.json()
        price = data["chart"]["result"][0]["meta"]["regularMarketPrice"]

    trade = record_trade(aid, {
        "symbol": symbol,
        "side": side,
        "quantity": quantity,
        "price": price,
    })

    if not trade:
        return {"error": f"Account {aid} not found"}
    if "error" in trade:
        return {"error": trade["error"]}

    return {
        "status": "executed",
        "trade": trade,
        "message": f"{side.upper()} {quantity} {symbol} @ ${price:,.2f}",
    }


async def _list_agentic_accounts(args: dict) -> dict:
    from agtrade.agentic.account import list_accounts
    accounts = list_accounts()
    return {
        "accounts": [
            {
                "id": a["id"],
                "name": a["name"],
                "balance": a["balance"],
                "initial_balance": a["initial_balance"],
                "trades": len(a.get("trades", [])),
                "created_at": a["created_at"],
            }
            for a in accounts
        ]
    }


async def main():
    from mcp import stdio_server
    from mcp.server.lowlevel import NotificationOptions
    async with stdio_server() as (read, write):
        await server.run(
            read,
            write,
            InitializationOptions(
                server_name="AgTrade",
                server_version="0.3.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                ),
            ),
        )


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    asyncio.run(main())
