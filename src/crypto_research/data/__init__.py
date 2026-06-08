"""Data collection module — aggregates data from multiple crypto sources."""

from __future__ import annotations

import asyncio
from typing import Any, Optional

from crypto_research.config import AgentConfig
from crypto_research.data.coingecko import CoinGeckoSource
from crypto_research.data.defillama import DefiLlamaSource
from crypto_research.data.etherscan import EtherscanSource
from crypto_research.data.web import WebScraper
from crypto_research.data.cryptopanic import CryptoPanicSource
from crypto_research.data.dune import DuneSource
from crypto_research.utils.logging import get_logger

logger = get_logger("data")


class DataCollector:
    """Orchestrates data collection from multiple sources."""

    def __init__(self, config: AgentConfig):
        self.config = config
        self.sources = self._init_sources()

    def _init_sources(self) -> dict[str, Any]:
        """Initialize enabled data sources."""
        sources = {}

        # Always-on free sources
        sources["coingecko"] = CoinGeckoSource(self.config)
        sources["defillama"] = DefiLlamaSource(self.config)
        sources["web"] = WebScraper(self.config)
        sources["cryptopanic"] = CryptoPanicSource(self.config)

        # API-key sources
        ds_config = self.config.data_sources
        if "etherscan" in ds_config and ds_config["etherscan"].enabled:
            sources["etherscan"] = EtherscanSource(self.config)
        if "dune" in ds_config and ds_config["dune"].enabled:
            sources["dune"] = DuneSource(self.config)

        logger.info(f"Initialized {len(sources)} data sources: {list(sources.keys())}")
        return sources

    async def collect(
        self, project: str, focus: Optional[list[str]] = None
    ) -> dict[str, Any]:
        """
        Collect data from all enabled sources.

        Args:
            project: Project name or token symbol
            focus: Specific areas to focus collection on

        Returns:
            Aggregated data from all sources.
        """
        logger.info(f"Collecting data for: {project}")
        tasks = []
        source_names = []

        for name, source in self.sources.items():
            if self._should_collect(name, focus):
                tasks.append(self._fetch_with_timeout(name, source, project))
                source_names.append(name)

        results = await asyncio.gather(*tasks, return_exceptions=True)

        data = {}
        success_count = 0
        for name, result in zip(source_names, results):
            if isinstance(result, Exception):
                data[name] = {"error": str(result), "status": "failed"}
                logger.warning(f"Source {name} failed: {result}")
            else:
                data[name] = result
                if "error" not in result:
                    success_count += 1
                logger.debug(f"Source {name}: collected {len(str(result))} chars")

        logger.info(f"Collection complete: {success_count}/{len(source_names)} sources succeeded")
        return data

    async def _fetch_with_timeout(self, name: str, source: Any, project: str) -> Any:
        """Fetch from a source with timeout."""
        try:
            return await asyncio.wait_for(source.fetch(project), timeout=30)
        except asyncio.TimeoutError:
            return {"error": f"Source {name} timed out (30s)", "status": "timeout"}

    @staticmethod
    def _should_collect(source_name: str, focus: Optional[list[str]]) -> bool:
        """Determine if a source should be queried based on focus areas."""
        if not focus:
            return True

        focus_map = {
            "coingecko": ["market", "price", "volume", "marketcap"],
            "defillama": ["tvl", "defi", "protocol", "yield"],
            "etherscan": ["onchain", "contract", "holders", "transactions"],
            "cryptopanic": ["news", "sentiment", "social"],
            "dune": ["analytics", "onchain", "metrics"],
            "web": ["whitepaper", "team", "social", "audit", "news"],
        }

        source_focus = focus_map.get(source_name, [])
        return any(f in source_focus for f in focus)
