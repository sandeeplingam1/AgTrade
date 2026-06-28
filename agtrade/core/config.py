import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


def str_to_bool(val: str | None, default: bool = False) -> bool:
    if val is None:
        return default
    return val.lower() in ("1", "true", "yes", "on")


@dataclass
class ExchangeConfig:
    name: str = ""
    api_key: str = ""
    api_secret: str = ""
    testnet: bool = True


@dataclass
class StrategyConfig:
    name: str = "ensemble"
    params: dict = field(default_factory=dict)


@dataclass
class RiskConfig:
    max_position_size_pct: float = 0.25
    max_drawdown_pct: float = 0.15
    max_daily_loss_pct: float = 0.05
    stop_loss_pct: float = 0.02
    take_profit_pct: float = 0.05


@dataclass
class Config:
    exchange: ExchangeConfig = field(default_factory=ExchangeConfig)
    strategy: StrategyConfig = field(default_factory=StrategyConfig)
    risk: RiskConfig = field(default_factory=RiskConfig)
    symbols: list[str] = field(default_factory=lambda: ["BTC/USDT"])
    check_interval_seconds: int = 60
    news_interval_seconds: int = 300
    news_api_key: str = ""
    hold_before_event_minutes: int = 30
    hold_after_event_minutes: int = 15
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    log_level: str = "INFO"
    data_dir: str = "data"

    @classmethod
    def from_env(cls) -> "Config":
        exchange = ExchangeConfig(
            name=os.getenv("EXCHANGE", "binance"),
            api_key=os.getenv("EXCHANGE_API_KEY", ""),
            api_secret=os.getenv("EXCHANGE_API_SECRET", ""),
            testnet=str_to_bool(os.getenv("TESTNET", "true")),
        )

        strategy = StrategyConfig(
            name=os.getenv("STRATEGY", "ensemble"),
            params={
                "fast_period": int(os.getenv("MA_FAST_PERIOD", "10")),
                "slow_period": int(os.getenv("MA_SLOW_PERIOD", "30")),
                "rsi_period": int(os.getenv("RSI_PERIOD", "14")),
                "overbought": int(os.getenv("RSI_OVERBOUGHT", "70")),
                "oversold": int(os.getenv("RSI_OVERSOLD", "30")),
                "sentiment_threshold": float(os.getenv("SENTIMENT_THRESHOLD", "0.35")),
            },
        )

        risk = RiskConfig(
            max_position_size_pct=float(os.getenv("MAX_POSITION_SIZE_PCT", "0.25")),
            max_drawdown_pct=float(os.getenv("MAX_DRAWDOWN_PCT", "0.15")),
            max_daily_loss_pct=float(os.getenv("MAX_DAILY_LOSS_PCT", "0.05")),
            stop_loss_pct=float(os.getenv("STOP_LOSS_PCT", "0.02")),
            take_profit_pct=float(os.getenv("TAKE_PROFIT_PCT", "0.05")),
        )

        symbols_raw = os.getenv("SYMBOLS", "BTC/USDT")
        symbols = [s.strip() for s in symbols_raw.split(",")]

        return cls(
            exchange=exchange,
            strategy=strategy,
            risk=risk,
            symbols=symbols,
            check_interval_seconds=int(os.getenv("CHECK_INTERVAL", "60")),
            news_interval_seconds=int(os.getenv("NEWS_INTERVAL", "300")),
            news_api_key=os.getenv("NEWSAPI_KEY", ""),
            hold_before_event_minutes=int(os.getenv("HOLD_BEFORE_EVENT_MINUTES", "30")),
            hold_after_event_minutes=int(os.getenv("HOLD_AFTER_EVENT_MINUTES", "15")),
            telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
            telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID", ""),
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            data_dir=os.getenv("DATA_DIR", "data"),
        )
