import logging
from typing import Optional

import httpx

logger = logging.getLogger(__name__)


class TelegramNotifier:
    def __init__(self, bot_token: str = "", chat_id: str = ""):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self._enabled = bool(bot_token and chat_id)
        if self._enabled:
            logger.info("Telegram notifications enabled")
        else:
            logger.info("Telegram notifications disabled (set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID)")

    async def send(self, message: str, parse_mode: str = "Markdown") -> bool:
        if not self._enabled:
            return False
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.post(
                    f"https://api.telegram.org/bot{self.bot_token}/sendMessage",
                    json={
                        "chat_id": self.chat_id,
                        "text": message,
                        "parse_mode": parse_mode,
                        "disable_web_page_preview": True,
                    },
                )
                resp.raise_for_status()
                return True
        except Exception as e:
            logger.error(f"Telegram send failed: {e}")
            return False

    async def send_trade(self, symbol: str, side: str, entry_price: float,
                         quantity: float, pnl_pct: float = None, exit_reason: str = None):
        if not self._enabled:
            return
        if exit_reason:
            emoji = "🔴" if pnl_pct and pnl_pct < 0 else "🟢"
            msg = (
                f"{emoji} *Trade Closed*\n"
                f"`{symbol}` | {side}\n"
                f"Exit: `${entry_price:.2f}`\n"
                f"PnL: `{pnl_pct:+.2f}%`\n"
                f"Reason: {exit_reason}"
            )
        else:
            msg = (
                f"🟢 *Trade Opened*\n"
                f"`{symbol}` | {side}\n"
                f"Entry: `${entry_price:.2f}`\n"
                f"Qty: `{quantity:.6f}`"
            )
        await self.send(msg)

    async def send_daily_pnl(self, total_pnl: float, win_rate: float,
                              trade_count: int, sharpe: float):
        if not self._enabled:
            return
        emoji = "📈" if total_pnl >= 0 else "📉"
        msg = (
            f"{emoji} *Daily P&L Summary*\n"
            f"PnL: `{total_pnl:+.2f}`\n"
            f"Win Rate: `{win_rate:.1f}%`\n"
            f"Trades: `{trade_count}`\n"
            f"Sharpe: `{sharpe:.2f}`"
        )
        await self.send(msg)

    async def send_alert(self, level: str, message: str):
        if not self._enabled:
            return
        emoji_map = {"info": "ℹ️", "warning": "⚠️", "error": "🚨", "critical": "🆘"}
        emoji = emoji_map.get(level, "ℹ️")
        msg = f"{emoji} *{level.upper()}*: {message}"
        await self.send(msg)

    async def send_error(self, error: str, context: str = ""):
        await self.send_alert("error", f"{context}: `{error}`" if context else f"`{error}`")

    async def send_startup(self, symbols: list[str], exchange: str, strategies: list[str]):
        if not self._enabled:
            return
        msg = (
            f"🤖 *AgTrade Started*\n"
            f"Exchange: `{exchange}`\n"
            f"Symbols: `{', '.join(symbols)}`\n"
            f"Strategies: `{', '.join(strategies)}`"
        )
        await self.send(msg)

    async def send_shutdown(self, summary: dict):
        if not self._enabled:
            return
        msg = (
            f"🛑 *AgTrade Stopped*\n"
            f"Total PnL: `{summary.get('total_pnl', 0):+.2f}`\n"
            f"Win Rate: `{summary.get('win_rate', 0)}%`\n"
            f"Trades: `{summary.get('total_trades', 0)}`\n"
            f"Sharpe: `{summary.get('sharpe_ratio', 0):.2f}`"
        )
        await self.send(msg)

    async def send_calendar_alert(self, events: list):
        if not self._enabled or not events:
            return
        lines = ["📅 *Upcoming High-Impact Events*"]
        for e in events[:5]:
            lines.append(f"• {e.title} ({e.timestamp.strftime('%H:%M UTC')})")
        await self.send("\n".join(lines))
