"""Etherscan data source — on-chain metrics, contract data, holder info."""

from __future__ import annotations

import os
from typing import Any

import aiohttp

from crypto_research.config import AgentConfig


BASE_URL = "https://api.etherscan.io/api"


class EtherscanSource:
    """Etherscan API connector for on-chain data."""

    def __init__(self, config: AgentConfig):
        self.config = config
        self.api_key = os.getenv("ETHERSCAN_API_KEY", "")

    async def fetch(self, project: str) -> dict[str, Any]:
        """Fetch on-chain data for a project."""
        if not self.api_key:
            return {"error": "Etherscan API key not configured"}

        async with aiohttp.ClientSession() as session:
            # Note: In production, you'd resolve project name to contract address
            # For now, return placeholder structure
            return {
                "note": "Etherscan integration requires contract address resolution",
                "available_metrics": [
                    "token_transfers",
                    "holder_count",
                    "contract_verification",
                    "transaction_history",
                    "internal_transactions",
                ],
            }

    async def get_token_info(self, session: aiohttp.ClientSession, contract: str) -> dict[str, Any]:
        """Fetch token information from contract."""
        params = {
            "module": "token",
            "action": "tokeninfo",
            "contractaddress": contract,
            "apikey": self.api_key,
        }
        async with session.get(BASE_URL, params=params) as resp:
            if resp.status != 200:
                return {"error": "Failed to fetch token info"}
            data = await resp.json()
            return data.get("result", {})

    async def get_holder_count(self, session: aiohttp.ClientSession, contract: str) -> int:
        """Get approximate holder count."""
        params = {
            "module": "token",
            "action": "tokenholderlist",
            "contractaddress": contract,
            "page": "1",
            "offset": "1",
            "apikey": self.api_key,
        }
        async with session.get(BASE_URL, params=params) as resp:
            if resp.status != 200:
                return 0
            data = await resp.json()
            return len(data.get("result", []))
