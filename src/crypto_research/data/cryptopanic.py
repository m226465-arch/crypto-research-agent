"""CryptoPanic data source — news aggregator with sentiment."""

from __future__ import annotations

import os
from typing import Any

import aiohttp

from crypto_research.config import AgentConfig


BASE_URL = "https://cryptopanic.com/api/v1"


class CryptoPanicSource:
    """CryptoPanic API connector for news and sentiment."""

    def __init__(self, config: AgentConfig):
        self.config = config
        self.api_key = os.getenv("CRYPTOPANIC_API_KEY", "")

    async def fetch(self, project: str) -> dict[str, Any]:
        """Fetch news and sentiment for a project."""
        if not self.api_key:
            return {"error": "CryptoPanic API key not configured", "status": "skipped"}

        async with aiohttp.ClientSession() as session:
            news = await self._get_news(session, project)
            return news

    async def _get_news(self, session: aiohttp.ClientSession, query: str) -> dict[str, Any]:
        """Fetch recent news posts."""
        url = f"{BASE_URL}/posts/"
        params = {
            "auth_token": self.api_key,
            "currencies": query,
            "kind": "news",
            "filter": "important",
            "regions": "en",
        }

        async with session.get(url, params=params) as resp:
            if resp.status != 200:
                return {"error": f"CryptoPanic API error: {resp.status}"}
            data = await resp.json()

        results = data.get("results", [])
        articles = []
        for post in results[:10]:
            articles.append({
                "title": post.get("title"),
                "url": post.get("url"),
                "source": post.get("source", {}).get("title"),
                "published": post.get("published_at"),
                "votes": {
                    "positive": post.get("votes", {}).get("positive", 0),
                    "negative": post.get("votes", {}).get("negative", 0),
                    "important": post.get("votes", {}).get("important", 0),
                    "liked": post.get("votes", {}).get("liked", 0),
                },
            })

        # Calculate sentiment
        total_pos = sum(a["votes"]["positive"] for a in articles)
        total_neg = sum(a["votes"]["negative"] for a in articles)
        total = total_pos + total_neg
        sentiment = (total_pos / total * 100) if total > 0 else 50

        return {
            "articles": articles,
            "article_count": len(articles),
            "sentiment_pct": round(sentiment, 1),
            "total_votes": total,
        }
