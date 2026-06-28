"""Sandbox accounts for AI agents — isolated, pre-funded, paper-trading only."""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

ACCOUNTS_FILE = Path("data/agentic_accounts.json")


def _load() -> dict:
    if ACCOUNTS_FILE.exists():
        try:
            return json.loads(ACCOUNTS_FILE.read_text())
        except Exception:
            pass
    return {}


def _save(data: dict):
    ACCOUNTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    ACCOUNTS_FILE.write_text(json.dumps(data, indent=2))


def create_account(name: str = "AI Agent", initial_balance: float = 10000.0) -> dict:
    accounts = _load()
    aid = str(uuid.uuid4())[:12]
    account = {
        "id": aid,
        "name": name,
        "balance": initial_balance,
        "initial_balance": initial_balance,
        "equity": initial_balance,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "trades": [],
        "status": "active",
    }
    accounts[aid] = account
    _save(accounts)
    return account


def get_account(account_id: str) -> dict | None:
    return _load().get(account_id)


def list_accounts() -> list[dict]:
    return list(_load().values())


def get_balance(account_id: str) -> float | None:
    acc = get_account(account_id)
    return acc["balance"] if acc else None


def record_trade(account_id: str, trade: dict) -> dict | None:
    accounts = _load()
    acc = accounts.get(account_id)
    if not acc:
        return None

    side = trade.get("side", "buy")
    price = float(trade.get("price", 0))
    quantity = float(trade.get("quantity", 0))
    symbol = trade.get("symbol", "")

    cost = price * quantity
    if side == "buy":
        if cost > acc["balance"]:
            return {"error": "Insufficient balance"}
        acc["balance"] -= cost
        acc.setdefault("positions", {})
        pos = acc["positions"].get(symbol, {"quantity": 0, "avg_price": 0})
        total_qty = pos["quantity"] + quantity
        total_cost = pos["avg_price"] * pos["quantity"] + cost
        pos["quantity"] = total_qty
        pos["avg_price"] = total_cost / total_qty if total_qty > 0 else 0
        acc["positions"][symbol] = pos
    else:
        pos = acc.get("positions", {}).get(symbol)
        if not pos or pos["quantity"] < quantity:
            return {"error": "Insufficient position"}
        proceeds = price * quantity
        acc["balance"] += proceeds
        pos["quantity"] -= quantity
        pnl = (price - pos["avg_price"]) * quantity
        if pos["quantity"] <= 0:
            acc["positions"].pop(symbol, None)
        trade["pnl"] = round(pnl, 2)

    acc["equity"] = acc["balance"]
    trade["id"] = str(uuid.uuid4())[:8]
    trade["timestamp"] = datetime.now(timezone.utc).isoformat()
    trade["mode"] = "agentic"
    acc.setdefault("trades", []).append(trade)
    _save(accounts)
    return trade


def get_account_trades(account_id: str) -> list[dict]:
    acc = get_account(account_id)
    return acc.get("trades", []) if acc else []


def get_account_performance(account_id: str) -> dict | None:
    acc = get_account(account_id)
    if not acc:
        return None
    trades = acc.get("trades", [])
    closed = [t for t in trades if t.get("pnl") is not None]
    total_pnl = sum(t["pnl"] for t in closed)
    wins = sum(1 for t in closed if t["pnl"] > 0)
    return {
        "total_trades": len(closed),
        "total_pnl": round(total_pnl, 2),
        "win_rate": round(wins / len(closed) * 100, 1) if closed else 0,
        "balance": acc["balance"],
        "return_pct": round(((acc["balance"] - acc["initial_balance"]) / acc["initial_balance"]) * 100, 2),
    }
