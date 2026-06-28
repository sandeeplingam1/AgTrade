import asyncio
import logging
import signal
from datetime import datetime, timezone

from agtrade.core.config import Config
from agtrade.core.engine import TradingEngine
from agtrade.exchanges.factory import create_exchange
from agtrade.strategies.moving_average import MovingAverageCrossover
from agtrade.strategies.rsi_strategy import RSIStrategy
from agtrade.strategies.sentiment_strategy import SentimentStrategy
from agtrade.agents.market_agent import MarketAgent
from agtrade.agents.news_agent import NewsAgent
from agtrade.agents.regime_agent import RegimeAgent
from agtrade.agents.calendar_agent import CalendarAgent
from agtrade.agents.signal_agent import EnsembleSignalAgent
from agtrade.agents.risk_agent import AdaptiveRiskAgent
from agtrade.agents.portfolio_agent import PortfolioAgent
from agtrade.agents.execution_agent import SmartExecutionAgent
from agtrade.orders.manager import OrderManager
from agtrade.database.store import TradeDB
from agtrade.notifications.telegram import TelegramNotifier
from agtrade.analysis.performance import PerformanceTracker
from agtrade.utils.logger import setup_logging

logger = logging.getLogger(__name__)


async def main():
    cfg = Config.from_env()
    setup_logging(level=cfg.log_level)

    logger.info("=" * 60)
    logger.info("  AgTrade v0.3 - Autonomous Trading Intelligence")
    logger.info("  Agents: Market | News | Regime | Calendar | Signal | Risk | Portfolio | Execution")
    logger.info("=" * 60)

    engine = TradingEngine()
    db = TradeDB(db_path=f"{cfg.data_dir}/agtrade.db")
    perf = PerformanceTracker(data_dir=cfg.data_dir)
    notifier = TelegramNotifier(
        bot_token=cfg.telegram_bot_token,
        chat_id=cfg.telegram_chat_id,
    )

    exchange = create_exchange(
        cfg.exchange.name,
        api_key=cfg.exchange.api_key,
        api_secret=cfg.exchange.api_secret,
        testnet=cfg.exchange.testnet,
    )
    await exchange.connect()

    order_manager = OrderManager(exchange)

    strategies = [
        MovingAverageCrossover(params=cfg.strategy.params),
        RSIStrategy(params=cfg.strategy.params),
        SentimentStrategy(params=cfg.strategy.params),
    ]

    market_agent = MarketAgent(
        exchange=exchange,
        symbols=cfg.symbols,
        event_bus=engine.event_bus,
        config={"check_interval": cfg.check_interval_seconds},
    )
    news_agent = NewsAgent(
        symbols=cfg.symbols,
        event_bus=engine.event_bus,
        config={"newsapi_key": cfg.news_api_key},
    )
    regime_agent = RegimeAgent(event_bus=engine.event_bus)
    calendar_agent = CalendarAgent(
        event_bus=engine.event_bus,
        symbols=cfg.symbols,
        config={
            "hold_before_event_minutes": cfg.hold_before_event_minutes,
            "hold_after_event_minutes": cfg.hold_after_event_minutes,
        },
    )
    signal_agent = EnsembleSignalAgent(
        strategies=strategies,
        event_bus=engine.event_bus,
    )
    risk_agent = AdaptiveRiskAgent(
        event_bus=engine.event_bus,
        config={
            "max_position_size_pct": cfg.risk.max_position_size_pct,
            "max_drawdown_pct": cfg.risk.max_drawdown_pct,
            "max_daily_loss_pct": cfg.risk.max_daily_loss_pct,
            "stop_loss_pct": cfg.risk.stop_loss_pct,
            "take_profit_pct": cfg.risk.take_profit_pct,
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
    )

    agent_list = [
        market_agent, news_agent, regime_agent, calendar_agent,
        signal_agent, risk_agent, portfolio_agent, execution_agent,
    ]
    for agent in agent_list:
        engine.register_agent(agent)

    await notifier.send_startup(
        symbols=cfg.symbols,
        exchange=cfg.exchange.name,
        strategies=[s.name for s in strategies],
    )

    async def on_trade_closed(**data):
        trade = data.get("trade", {})
        if trade:
            db.save_trade(trade)
            await notifier.send_trade(
                symbol=trade.get("symbol", ""),
                side=trade.get("side", ""),
                entry_price=trade.get("entry_price", 0),
                quantity=trade.get("quantity", 0),
                pnl_pct=trade.get("pnl_pct"),
                exit_reason=trade.get("exit_reason"),
            )

    async def on_risk_alert(**data):
        await notifier.send_alert("warning", data.get("message", ""))

    async def on_daily_snapshot(**data):
        now = datetime.now(timezone.utc)
        today = now.strftime("%Y-%m-%d")
        summary = perf.summary()
        db.save_performance_snapshot(
            date=today,
            total_pnl=summary["total_pnl"],
            win_rate=summary["win_rate"],
            sharpe=summary["sharpe_ratio"],
            max_drawdown=0,
            trade_count=summary["total_trades"],
            equity=0,
        )
        if now.hour == 0 and now.minute < 5:
            await notifier.send_daily_pnl(
                total_pnl=summary["total_pnl"],
                win_rate=summary["win_rate"],
                trade_count=summary["total_trades"],
                sharpe=summary["sharpe_ratio"],
            )

    engine.event_bus.subscribe("trade_closed", on_trade_closed)
    engine.event_bus.subscribe("risk_alert", on_risk_alert)

    logger.info(f"Trading: {cfg.symbols}")
    logger.info(f"Exchange: {cfg.exchange.name} ({'testnet' if cfg.exchange.testnet else 'live'})")
    logger.info(f"Strategies: {[s.name for s in strategies]}")
    logger.info(f"Telegram: {'ON' if cfg.telegram_bot_token else 'OFF'}")
    logger.info(f"Database: {cfg.data_dir}/agtrade.db")

    loop = asyncio.get_running_loop()
    stop_event = asyncio.Event()

    def shutdown():
        logger.info("Shutdown signal received...")
        stop_event.set()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, shutdown)
        except NotImplementedError:
            pass

    try:
        await engine.start()
        await stop_event.wait()
    except (KeyboardInterrupt, asyncio.CancelledError):
        logger.info("Shutdown requested...")
    finally:
        await engine.stop()
        await exchange.disconnect()
        summary = perf.summary()
        await notifier.send_shutdown(summary)
        db.close()

        logger.info("-" * 40)
        logger.info("FINAL PERFORMANCE")
        logger.info(f"  Trades:     {summary['total_trades']}")
        logger.info(f"  Win Rate:   {summary['win_rate']}%")
        logger.info(f"  Total P&L:  {summary['total_pnl']}")
        logger.info(f"  Sharpe:     {summary['sharpe_ratio']}")
        logger.info("-" * 40)
        logger.info("AgTrade stopped.")


def run():
    """Sync entry point for console_scripts."""
    asyncio.run(main())


if __name__ == "__main__":
    asyncio.run(main())
