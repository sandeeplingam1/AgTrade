import asyncio
import logging
from typing import Any

from agtrade.core.agent import BaseAgent
from agtrade.news.fetcher import NewsFetcher, NewsArticle
from agtrade.news.sentiment import SentimentAnalyzer

logger = logging.getLogger(__name__)


class NewsAgent(BaseAgent):
    def __init__(self, symbols: list[str], event_bus, config: dict[str, Any] = None):
        super().__init__(name="news_agent", event_bus=event_bus, config=config)
        self.symbols = symbols
        self.fetcher = NewsFetcher(config)
        self.sentiment = SentimentAnalyzer()
        self._latest_articles: list[NewsArticle] = []
        self._symbol_sentiment: dict[str, float] = {}
        self._interval = 300

    async def on_start(self):
        await super().on_start()
        self._task = asyncio.create_task(self._news_loop())

    async def on_event(self, event_type: str, **data):
        pass

    async def _news_loop(self):
        while self._running:
            try:
                articles = await self.fetcher.fetch_for_symbols(self.symbols)
                if articles:
                    self._latest_articles = articles
                    sentiment_scores = self.sentiment.analyze_batch(articles)
                    self._symbol_sentiment = sentiment_scores
                    logger.info(
                        f"News: {len(articles)} articles, "
                        + ", ".join(f"{s}={v:.2f}" for s, v in sentiment_scores.items())
                    )
                    self.emit("news_sentiment", sentiment=sentiment_scores, articles=articles)
                await asyncio.sleep(self._interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"NewsAgent error: {e}")
                await asyncio.sleep(30)

    def get_sentiment(self, symbol: str) -> float:
        return self._symbol_sentiment.get(symbol, 0.0)

    def get_latest_articles(self) -> list[NewsArticle]:
        return self._latest_articles
