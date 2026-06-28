from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Optional


@dataclass
class Position:
    symbol: str
    quantity: Decimal
    entry_price: Decimal
    current_price: Decimal
    unrealized_pnl: Decimal = Decimal("0")
    realized_pnl: Decimal = Decimal("0")
    opened_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    @property
    def value(self) -> Decimal:
        return self.quantity * self.current_price

    @property
    def pnl_percent(self) -> float:
        if self.entry_price == 0:
            return 0.0
        return float((self.current_price - self.entry_price) / self.entry_price * 100)


@dataclass
class Portfolio:
    total_equity: Decimal = Decimal("0")
    cash: Decimal = Decimal("0")
    positions: dict[str, Position] = field(default_factory=dict)
    total_unrealized_pnl: Decimal = Decimal("0")
    total_realized_pnl: Decimal = Decimal("0")

    @property
    def positions_count(self) -> int:
        return len(self.positions)

    @property
    def exposure(self) -> Decimal:
        return sum(p.value for p in self.positions.values())
