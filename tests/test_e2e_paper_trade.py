"""
End-to-end paper trading test.

Runs the full agent pipeline against Binance testnet.
Requires TESTNET=true and valid testnet API keys in .env.

This is the closest we can get to a real-money test without
actually using real money. Run this before any live deployment.

Usage:
    TESTNET=true python -m pytest tests/test_e2e_paper_trade.py -v -s
"""

import asyncio
import logging
import os
import pytest

from agtrade.core.config import Config
from agtrade.core.engine import TradingEngine
from agtrade.exchanges.factory import create_exchange
from agtrade.strategies.moving_average import MovingAverageCrossover
from agtrade.strategies.rsi_strategy import RSIStrategy
from agtrade.strategies.sentiment_strategy import SentimentStrategy
from agtrade.agents.market_agent import MarketAgent
from agtrade.agents.regime_agent import RegimeAgent
from agtrade.agents.signal_agent import EnsembleSignalAgent
from agtrade.agents.risk_agent import AdaptiveRiskAgent
from agtrade.agents.portfolio_agent import PortfolioAgent
from agtrade.agents.execution_agent import SmartExecutionAgent
from agtrade.orders.manager import OrderManager
from agtrade.utils.logger import setup_logging

logger = logging.getLogger(__name__)

REQUIRED_ENV_VARS = ["EXCHANGE_API_KEY", "EXCHANGE_API_SECRET"]


@pytest.mark.skipif(
    not all(os.getenv(v) for v in REQUIRED_ENV_VARS),
    reason=f"Missing required env vars: {REQUIRED_ENV_VARS}. Set in .env file.",
)
@pytest.mark.asyncio
async def test_paper_trading_pipeline():
    setup_logging(level="DEBUG")

    cfg = Config.from_env()
    cfg.exchange.testnet = True

    logger.info("=" * 50)
    logger.info("E2E PAPER TRADING TEST")
    logger.info(f"Exchange: {cfg.exchange.name} (testnet)")
    logger.info(f"Symbols: {cfg.symbols}")
    logger.info("=" * 50)

    engine = TradingEngine()

    exchange = create_exchange(
        cfg.exchange.name,
        api_key=cfg.exchange.api_key,
        api_secret=cfg.exchange.api_secret,
        testnet=True,
    )
    await exchange.connect()

    try:
        ticker = await exchange.fetch_ticker(cfg.symbols[0])
        logger.info(f"API CONNECTED: {cfg.symbols[0]} bid={ticker.bid} ask={ticker.ask}")
    except Exception as e:
        pytest.fail(f"Exchange connection failed: {e}")

    candles = await exchange.fetch_candles(cfg.symbols[0], interval="1h", limit=50)
    assert len(candles) >= 10, "Should receive at least 10 candles"

    balance = await exchange.fetch_balance()
    logger.info(f"Balance: {balance.total_equity} USDT")
    assert balance.total_equity > 0, "Testnet account should have funds"

    strategies = [
        MovingAverageCrossover(params=cfg.strategy.params),
        RSIStrategy(params=cfg.strategy.params),
        SentimentStrategy(params=cfg.strategy.params),
    ]

    order_manager = OrderManager(exchange, state_path="/tmp/agtrade_e2e_test.json")

    market_agent = MarketAgent(
        exchange=exchange,
        symbols=cfg.symbols,
        event_bus=engine.event_bus,
        config={"check_interval": 5},
    )
    regime_agent = RegimeAgent(event_bus=engine.event_bus)
    signal_agent = EnsembleSignalAgent(
        strategies=strategies,
        event_bus=engine.event_bus,
    )
    risk_agent = AdaptiveRiskAgent(
        event_bus=engine.event_bus,
        config={
            "max_position_size_pct": 0.1,
            "max_drawdown_pct": 0.15,
            "max_daily_loss_pct": 0.05,
            "stop_loss_pct": 0.02,
            "take_profit_pct": 0.03,
        },
    )
    portfolio_agent = PortfolioAgent(
        exchange=exchange,
        event_bus=engine.event_bus,
    )
    execution_agent = SmartExecutionAgent(
        exchange=exchange,
        event_bus=engine.event_bus,
        order_manager=order_manager,
        config={
            "use_limit_orders": False,
            "trade_check_interval": 5,
            "data_dir": "/tmp",
        },
    )

    engine.register_agent(market_agent)
    engine.register_agent(regime_agent)
    engine.register_agent(signal_agent)
    engine.register_agent(risk_agent)
    engine.register_agent(portfolio_agent)
    engine.register_agent(execution_agent)

    try:
        await engine.start()
        logger.info("All agents started. Running for 20 seconds...")
        await asyncio.sleep(20)
    finally:
        await order_manager.close_all()
        await engine.stop()
        await exchange.disconnect()

    assert len(market_agent.symbols) > 0
    assert risk_agent._approved is not None

    logger.info("=" * 50)
    logger.info("E2E TEST COMPLETE")
    logger.info("=" * 50)
