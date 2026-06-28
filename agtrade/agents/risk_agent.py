import logging
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any

from agtrade.core.agent import BaseAgent
from agtrade.models.position import Portfolio

logger = logging.getLogger(__name__)


class AdaptiveRiskAgent(BaseAgent):
    def __init__(self, event_bus, config: dict[str, Any] = None):
        super().__init__(name="risk_agent", event_bus=event_bus, config=config)
        self.base_max_position_pct = float(config.get("max_position_size_pct", 0.25))
        self.max_drawdown_pct = float(config.get("max_drawdown_pct", 0.15))
        self.max_daily_loss_pct = float(config.get("max_daily_loss_pct", 0.05))
        self.base_stop_loss_pct = float(config.get("stop_loss_pct", 0.02))
        self.base_take_profit_pct = float(config.get("take_profit_pct", 0.05))
        self._daily_pnl = Decimal("0")
        self._peak_equity = Decimal("0")
        self._last_reset = datetime.now()
        self._approved = True
        self._current_volatility = "normal"
        self._consecutive_losses = 0

    async def on_start(self):
        await super().on_start()
        self.event_bus.subscribe("signal", self._on_signal)
        self.event_bus.subscribe("portfolio_update", self._on_portfolio_update)
        self.event_bus.subscribe("regime_update", self._on_regime_update)
        self.event_bus.subscribe("order_filled", self._on_order_filled)

    async def on_event(self, event_type: str, **data):
        pass

    async def _on_regime_update(self, **data):
        self._current_volatility = data.get("volatility", "normal")

    async def _on_order_filled(self, **data):
        order = data.get("order")
        if order and order.side.value == "sell":
            self._consecutive_losses += 1

    async def _on_portfolio_update(self, **data):
        portfolio: Portfolio | None = data.get("portfolio")
        if not portfolio:
            return

        now = datetime.now()
        if now - self._last_reset > timedelta(hours=24):
            self._daily_pnl = Decimal("0")
            self._consecutive_losses = 0
            self._last_reset = now

        self._daily_pnl = portfolio.total_realized_pnl + portfolio.total_unrealized_pnl

        if portfolio.total_equity > self._peak_equity:
            self._peak_equity = portfolio.total_equity

        drawdown = 0.0
        if self._peak_equity > 0:
            drawdown = float((self._peak_equity - portfolio.total_equity) / self._peak_equity)

        if drawdown > self.max_drawdown_pct:
            logger.warning(f"MAX DRAWDOWN: {drawdown:.2%} > {self.max_drawdown_pct:.2%}")
            self._approved = False
            self.emit("risk_alert", risk_type="max_drawdown",
                      message=f"Max drawdown {drawdown:.2%} exceeded. Halting.")

        daily_loss_pct = 0.0
        if self._peak_equity > 0:
            daily_loss_pct = float(abs(self._daily_pnl) / self._peak_equity)
        if daily_loss_pct > self.max_daily_loss_pct:
            logger.warning(f"MAX DAILY LOSS: {daily_loss_pct:.2%} > {self.max_daily_loss_pct:.2%}")
            self._approved = False
            self.emit("risk_alert", risk_type="max_daily_loss",
                      message=f"Daily loss {daily_loss_pct:.2%} limit hit. Halting.")

    async def _on_signal(self, **data):
        if not self._approved:
            self.emit("risk_block", symbol=data.get("symbol", ""),
                      reason="Trading halted by risk agent (drawdown/loss limit)")
            return

        signal = data.get("signal", {})
        action = signal.get("action", "hold")
        confidence = signal.get("confidence", 0.5)
        volatility = signal.get("volatility", self._current_volatility)

        vol_multiplier = {
            "very_high": 0.3,
            "high": 0.5,
            "normal": 1.0,
            "low": 1.3,
        }.get(volatility, 1.0)

        loss_multiplier = max(1.0 - (self._consecutive_losses * 0.15), 0.25)

        confidence_multiplier = min(confidence * 2.0, 1.0)

        position_size_pct = self.base_max_position_pct * vol_multiplier * loss_multiplier * confidence_multiplier
        position_size_pct = max(min(position_size_pct, 0.5), 0.02)

        stop_loss = self.base_stop_loss_pct
        take_profit = self.base_take_profit_pct

        if volatility in ("very_high", "high"):
            stop_loss *= 1.5
            take_profit *= 1.5

        if self._consecutive_losses >= 3:
            self.emit("risk_alert", risk_type="consecutive_losses",
                      message=f"{self._consecutive_losses} consecutive losses. Reducing size.")
        if self._consecutive_losses >= 5:
            self._approved = False
            self.emit("risk_alert", risk_type="too_many_losses",
                      message="5+ consecutive losses. Halting.")
            return

        if action in ("buy", "sell"):
            self.emit("approved_signal", **data, risk_params={
                "max_position_size_pct": round(position_size_pct, 4),
                "stop_loss_pct": round(stop_loss, 4),
                "take_profit_pct": round(take_profit, 4),
                "volatility": volatility,
                "confidence_multiplier": round(confidence_multiplier, 2),
                "vol_multiplier": round(vol_multiplier, 2),
            })

            logger.debug(
                f"Risk: pos={position_size_pct:.1%}, stop={stop_loss:.1%}, "
                f"tp={take_profit:.1%}, vol={volatility}, conf={confidence:.2f}"
            )

    def approve(self):
        self._approved = True
        self._consecutive_losses = 0

    @property
    def is_halted(self) -> bool:
        return not self._approved
