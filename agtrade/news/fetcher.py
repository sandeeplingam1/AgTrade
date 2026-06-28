import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

import httpx

logger = logging.getLogger(__name__)


@dataclass
class NewsArticle:
    title: str
    summary: str
    source: str
    url: str
    published_at: datetime
    symbols: list[str] = field(default_factory=list)
    sentiment_score: Optional[float] = None


class NewsFetcher:
    def __init__(self, config: dict = None):
        self.config = config or {}
        self.symbol_keywords = {
            "BTC": ["bitcoin", "btc", "crypto", "blockchain"],
            "ETH": ["ethereum", "eth", "crypto", "blockchain", "defi"],
            "AAPL": ["apple", "aapl", "iphone", "mac"],
            "TSLA": ["tesla", "tsla", "elon", "electric vehicle"],
            "SPY": ["spy", "s&p 500", "spx", "market"],
            "QQQ": ["qqq", "nasdaq", "tech stocks"],
        }

    async def fetch_all(self) -> list[NewsArticle]:
        tasks = [
            self._fetch_rss("https://feeds.content.dowjones.io/public/rss/mw_topstories"),
            self._fetch_rss("https://finance.yahoo.com/news/rssindex"),
            self._fetch_newsapi(),
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        articles = []
        for r in results:
            if isinstance(r, list):
                articles.extend(r)
            elif isinstance(r, Exception):
                logger.debug(f"News source failed: {r}")
        return articles

    async def fetch_for_symbols(self, symbols: list[str]) -> list[NewsArticle]:
        all_articles = await self.fetch_all()
        matched = []
        for article in all_articles:
            matched_symbols = self._match_symbols(article.title + " " + article.summary, symbols)
            if matched_symbols:
                article.symbols = matched_symbols
                matched.append(article)
        return matched

    async def _fetch_rss(self, url: str) -> list[NewsArticle]:
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
                resp.raise_for_status()
            import xml.etree.ElementTree as ET
            root = ET.fromstring(resp.text)
            articles = []
            for item in root.iter("item"):
                title = item.findtext("title", "")
                desc = item.findtext("description", "")
                link = item.findtext("link", "")
                pub_date = item.findtext("pubDate", "")
                parsed_date = datetime.now(timezone.utc)
                if pub_date:
                    try:
                        from email.utils import parsedate_to_datetime
                        parsed_date = parsedate_to_datetime(pub_date).replace(tzinfo=timezone.utc)
                    except Exception:
                        pass
                articles.append(NewsArticle(
                    title=title,
                    summary=desc,
                    source=url.split("/")[2],
                    url=link,
                    published_at=parsed_date,
                ))
            logger.info(f"Fetched {len(articles)} articles from {url}")
            return articles
        except Exception as e:
            logger.debug(f"RSS fetch failed for {url}: {e}")
            return []

    async def _fetch_newsapi(self) -> list[NewsArticle]:
        api_key = self.config.get("newsapi_key", "")
        if not api_key:
            return []
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(
                    "https://newsapi.org/v2/everything",
                    params={
                        "q": "stock market OR trading OR finance",
                        "language": "en",
                        "sortBy": "publishedAt",
                        "pageSize": 20,
                        "apiKey": api_key,
                    },
                )
                resp.raise_for_status()
                data = resp.json()
            articles = []
            for item in data.get("articles", []):
                articles.append(NewsArticle(
                    title=item.get("title", ""),
                    summary=item.get("description", ""),
                    source=item.get("source", {}).get("name", "newsapi"),
                    url=item.get("url", ""),
                    published_at=datetime.fromisoformat(item["publishedAt"].replace("Z", "+00:00")),
                ))
            return articles
        except Exception as e:
            logger.debug(f"NewsAPI fetch failed: {e}")
            return []

    def _match_symbols(self, text: str, symbols: list[str]) -> list[str]:
        text_lower = text.lower()
        matched = []
        for sym in symbols:
            keywords = self.symbol_keywords.get(sym, [sym.lower()])
            if any(kw in text_lower for kw in keywords):
                matched.append(sym)
        return matched
