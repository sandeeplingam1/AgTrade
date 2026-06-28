import logging

from agtrade.exchanges.base import BaseExchange
from agtrade.exchanges.binance import BinanceExchange
from agtrade.exchanges.alpaca import AlpacaExchange
from agtrade.exchanges.ibkr import InteractiveBrokersExchange

logger = logging.getLogger(__name__)

EXCHANGE_MAP = {
    "binance": BinanceExchange,
    "alpaca": AlpacaExchange,
    "interactive_brokers": InteractiveBrokersExchange,
    "ibkr": InteractiveBrokersExchange,
}


def create_exchange(name: str, **kwargs) -> BaseExchange:
    cls = EXCHANGE_MAP.get(name.lower())
    if cls is None:
        raise ValueError(f"Unsupported exchange: {name}. Supported: {list(EXCHANGE_MAP.keys())}")
    logger.info(f"Created exchange adapter: {name}")
    return cls(**kwargs)
