"""DeFiLlama data source — TVL, protocol data, yield information."""

from __future__ import annotations

from typing import Any

import aiohttp

from crypto_research.config import AgentConfig


BASE_URL = "https://api.llama.fi"


class DefiLlamaSource:
    """DeFiLlama API connector for DeFi protocol data."""

    def __init__(self, config: AgentConfig):
        self.config = config

    async def fetch(self, project: str) -> dict[str, Any]:
        """Fetch TVL and protocol data from DeFiLlama."""
        async with aiohttp.ClientSession() as session:
            # Search for protocol
            protocol = await self._search_protocol(session, project)
            if not protocol:
                return {"error": f"Protocol '{project}' not found on DeFiLlama"}

            # Fetch detailed data
            protocol_data = await self._get_protocol(session, protocol)
            return protocol_data

    async def _search_protocol(self, session: aiohttp.ClientSession, query: str) -> str | None:
        """Search for protocol slug."""
        url = f"{BASE_URL}/protocols"
        async with session.get(url) as resp:
            if resp.status != 200:
                return None
            protocols = await resp.json()
            query_lower = query.lower()
            for p in protocols:
                if query_lower in p.get("name", "").lower() or query_lower == p.get("slug", ""):
                    return p.get("slug")
            return None

    async def _get_protocol(self, session: aiohttp.ClientSession, slug: str) -> dict[str, Any]:
        """Fetch detailed protocol data."""
        url = f"{BASE_URL}/protocol/{slug}"
        async with session.get(url) as resp:
            if resp.status != 200:
                return {"error": f"Failed to fetch protocol data for {slug}"}
            data = await resp.json()

        # Get current TVL
        tvl_history = data.get("tvl", [])
        current_tvl = tvl_history[-1].get("totalLiquidityUSD", 0) if tvl_history else 0

        # TVL change (7d)
        tvl_7d = 0
        if len(tvl_history) >= 7:
            old_tvl = tvl_history[-7].get("totalLiquidityUSD", 0)
            if old_tvl > 0:
                tvl_7d = ((current_tvl - old_tvl) / old_tvl) * 100

        return {
            "name": data.get("name"),
            "slug": slug,
            "category": data.get("category"),
            "chains": data.get("chains", []),
            "tvl_usd": current_tvl,
            "tvl_change_7d_pct": tvl_7d,
            "mcap_tvl_ratio": data.get("mcapTvl"),
            "fdv": data.get("fdv"),
            "audits": data.get("audits"),
            "audit_links": data.get("audit_links", []),
            "url": data.get("url"),
            "twitter": data.get("twitter"),
            "github": data.get("github", []),
            "methodology": data.get("methodology"),
            "chain_tvls": {k: v for k, v in data.get("currentChainTvls", {}).items()},
        }
