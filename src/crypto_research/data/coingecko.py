"""CoinGecko data source — market data, price, volume, market cap."""

from __future__ import annotations

import os
from typing import Any

import aiohttp

from crypto_research.config import AgentConfig


BASE_URL = "https://api.coingecko.com/api/v3"


class CoinGeckoSource:
    """CoinGecko API connector for market data."""

    def __init__(self, config: AgentConfig):
        self.config = config
        self.api_key = os.getenv("COINGECKO_API_KEY", "")
        self.headers = {}
        if self.api_key:
            self.headers["x-cg-demo-api-key"] = self.api_key

    async def fetch(self, project: str) -> dict[str, Any]:
        """Fetch comprehensive market data for a project."""
        async with aiohttp.ClientSession(headers=self.headers) as session:
            # Search for the coin
            coin_id = await self._search_coin(session, project)
            if not coin_id:
                return {"error": f"Project '{project}' not found on CoinGecko"}

            # Fetch coin data
            coin_data = await self._get_coin_data(session, coin_id)
            return coin_data

    async def _search_coin(self, session: aiohttp.ClientSession, query: str) -> str | None:
        """Search for coin ID by name or symbol."""
        url = f"{BASE_URL}/search"
        async with session.get(url, params={"query": query}) as resp:
            if resp.status != 200:
                return None
            data = await resp.json()
            coins = data.get("coins", [])
            if not coins:
                return None
            # Return first match (most relevant)
            return coins[0].get("id")

    async def _get_coin_data(self, session: aiohttp.ClientSession, coin_id: str) -> dict[str, Any]:
        """Fetch detailed coin data."""
        url = f"{BASE_URL}/coins/{coin_id}"
        params = {
            "localization": "false",
            "tickers": "false",
            "community_data": "true",
            "developer_data": "true",
            "sparkline": "false",
        }
        async with session.get(url, params=params) as resp:
            if resp.status != 200:
                return {"error": f"Failed to fetch data for {coin_id}"}
            data = await resp.json()

        md = data.get("market_data", {})
        return {
            "id": data.get("id"),
            "symbol": data.get("symbol", "").upper(),
            "name": data.get("name"),
            "description": data.get("description", {}).get("en", "")[:1000],
            "categories": data.get("categories", []),
            "market_cap_rank": data.get("market_cap_rank"),
            "price_usd": md.get("current_price", {}).get("usd"),
            "price_change_24h": md.get("price_change_percentage_24h"),
            "price_change_7d": md.get("price_change_percentage_7d"),
            "price_change_30d": md.get("price_change_percentage_30d"),
            "market_cap_usd": md.get("market_cap", {}).get("usd"),
            "total_volume_usd": md.get("total_volume", {}).get("usd"),
            "circulating_supply": md.get("circulating_supply"),
            "total_supply": md.get("total_supply"),
            "max_supply": md.get("max_supply"),
            "ath_usd": md.get("ath", {}).get("usd"),
            "ath_change_pct": md.get("ath_change_percentage", {}).get("usd"),
            "atl_usd": md.get("atl", {}).get("usd"),
            "homepage": data.get("links", {}).get("homepage", [None])[0],
            "twitter": data.get("links", {}).get("twitter_screen_name"),
            "telegram": data.get("links", {}).get("telegram_channel_identifier"),
            "github": data.get("links", {}).get("repos_url", {}).get("github", []),
            "sentiment_up_pct": data.get("sentiment_votes_up_percentage"),
            "sentiment_down_pct": data.get("sentiment_votes_down_percentage"),
            "community_score": data.get("community_score"),
            "developer_score": data.get("developer_score"),
            "liquidity_score": data.get("liquidity_score"),
            "public_interest_score": data.get("public_interest_score"),
        }
