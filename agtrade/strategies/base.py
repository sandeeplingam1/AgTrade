from abc import ABC, abstractmethod
from typing import Any

from agtrade.models.market_data import Candle


class BaseStrategy(ABC):
    def __init__(self, name: str, params: dict[str, Any] = None):
        self.name = name
        self.params = params or {}

    @abstractmethod
    def generate_signal(self, candles: list[Candle]) -> dict[str, Any]:
        ...
