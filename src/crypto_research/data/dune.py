"""Dune Analytics data source — on-chain analytics queries."""

from __future__ import annotations

import os
from typing import Any

import aiohttp

from crypto_research.config import AgentConfig


BASE_URL = "https://api.dune.com/api/v1"


class DuneSource:
    """Dune Analytics API connector for on-chain analytics."""

    def __init__(self, config: AgentConfig):
        self.config = config
        self.api_key = os.getenv("DUNE_API_KEY", "")

    async def fetch(self, project: str) -> dict[str, Any]:
        """Fetch analytics data from Dune."""
        if not self.api_key:
            return {"error": "Dune API key not configured", "status": "skipped"}

        async with aiohttp.ClientSession() as session:
            # Search for popular queries about the project
            queries = await self._search_queries(session, project)
            return {"queries": queries, "note": "Execute specific queries for detailed data"}

    async def _search_queries(
        self, session: aiohttp.ClientSession, query: str
    ) -> list[dict[str, Any]]:
        """Search for public queries about a project."""
        url = f"{BASE_URL}/query/search"
        headers = {"X-Dune-API-Key": self.api_key}
        params = {"query": query, "limit": 5}

        async with session.get(url, headers=headers, params=params) as resp:
            if resp.status != 200:
                return []
            data = await resp.json()

        return [
            {
                "id": q.get("id"),
                "name": q.get("name"),
                "description": q.get("description", "")[:200],
                "author": q.get("author", {}).get("display_name"),
                "favorites": q.get("favorites", 0),
            }
            for q in data.get("results", [])
        ]

    async def execute_query(self, session: aiohttp.ClientSession, query_id: int) -> dict[str, Any]:
        """Execute a Dune query and return results."""
        headers = {"X-Dune-API-Key": self.api_key}

        # Execute
        url = f"{BASE_URL}/query/{query_id}/execute"
        async with session.post(url, headers=headers) as resp:
            if resp.status != 200:
                return {"error": f"Failed to execute query: {resp.status}"}
            execution = await resp.json()

        execution_id = execution.get("execution_id")
        if not execution_id:
            return {"error": "No execution ID returned"}

        # Poll for results
        import asyncio
        for _ in range(30):
            await asyncio.sleep(2)
            status_url = f"{BASE_URL}/execution/{execution_id}/status"
            async with session.get(status_url, headers=headers) as resp:
                if resp.status != 200:
                    continue
                status = await resp.json()
                if status.get("state") == "QUERY_STATE_COMPLETED":
                    break

        # Get results
        results_url = f"{BASE_URL}/execution/{execution_id}/results"
        async with session.get(results_url, headers=headers) as resp:
            if resp.status != 200:
                return {"error": "Failed to fetch results"}
            data = await resp.json()

        return {
            "rows": data.get("result", {}).get("rows", []),
            "row_count": data.get("result", {}).get("row_count", 0),
        }
