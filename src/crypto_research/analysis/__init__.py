"""Analysis engine — processes raw data into structured insights."""

from __future__ import annotations

from typing import Any, Optional

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from crypto_research.config import AgentConfig


RISK_ANALYSIS_PROMPT = """You are a crypto risk analyst. Analyze the provided data and
produce a structured risk assessment.

Output format (JSON-like):
- smart_contract_risk: {score: 1-10, factors: [...]}
- regulatory_risk: {score: 1-10, factors: [...]}
- market_risk: {score: 1-10, factors: [...]}
- team_risk: {score: 1-10, factors: [...]}
- liquidity_risk: {score: 1-10, factors: [...]}
- overall_risk: {score: 1-10, level: "low"|"medium"|"high"|"critical"}
- red_flags: [...]
- positive_signals: [...]
"""

TOKENOMICS_PROMPT = """Analyze the tokenomics of this crypto project.
Focus on: supply distribution, vesting schedules, utility, inflation/deflation mechanisms,
team allocation percentage, investor allocation, community allocation.
Identify any concerning patterns (high team allocation, short vesting, no utility, etc.)
"""

TECHNICAL_PROMPT = """Analyze the technical aspects of this crypto project.
Focus on: architecture, smart contract design, audit status, code quality indicators,
open source activity, technology stack, scalability approach, security measures.
"""


class AnalysisEngine:
    """Processes raw data into structured analysis."""

    def __init__(self, config: AgentConfig):
        self.config = config
        self.llm = ChatOpenAI(
            model=config.llm.model,
            temperature=0.1,
            max_tokens=config.analysis.max_tokens,
            api_key=config.llm.get_api_key(),
        )

    async def analyze(
        self,
        project: str,
        raw_data: dict[str, Any],
        focus: Optional[list[str]] = None,
    ) -> dict[str, Any]:
        """
        Analyze collected data and produce structured insights.

        Args:
            project: Project name
            raw_data: Raw data from DataCollector
            focus: Specific analysis areas to focus on

        Returns:
            Structured analysis results.
        """
        results = {}

        # Run analyses in parallel
        import asyncio
        tasks = {}

        if self.config.analysis.include_onchain:
            tasks["tokenomics"] = self._analyze_tokenomics(project, raw_data)
            tasks["risk"] = self._analyze_risk(project, raw_data)

        if self.config.analysis.include_social:
            tasks["social"] = self._analyze_social(project, raw_data)

        if self.config.analysis.include_audits:
            tasks["technical"] = self._analyze_technical(project, raw_data)

        completed = await asyncio.gather(*tasks.values(), return_exceptions=True)

        for name, result in zip(tasks.keys(), completed):
            if isinstance(result, Exception):
                results[name] = {"error": str(result)}
            else:
                results[name] = result

        return results

    async def _analyze_risk(self, project: str, data: dict) -> dict[str, Any]:
        """Produce risk assessment."""
        prompt = f"Project: {project}\n\nData:\n{self._summarize_data(data)}"
        messages = [
            SystemMessage(content=RISK_ANALYSIS_PROMPT),
            HumanMessage(content=prompt),
        ]
        response = await self.llm.ainvoke(messages)
        return {"type": "risk", "content": response.content}

    async def _analyze_tokenomics(self, project: str, data: dict) -> dict[str, Any]:
        """Analyze tokenomics."""
        prompt = f"Project: {project}\n\nData:\n{self._summarize_data(data)}"
        messages = [
            SystemMessage(content=TOKENOMICS_PROMPT),
            HumanMessage(content=prompt),
        ]
        response = await self.llm.ainvoke(messages)
        return {"type": "tokenomics", "content": response.content}

    async def _analyze_social(self, project: str, data: dict) -> dict[str, Any]:
        """Analyze social sentiment and community."""
        social_data = {}
        if "coingecko" in data and not isinstance(data["coingecko"], dict) or \
           "coingecko" in data and "error" not in data["coingecko"]:
            cg = data.get("coingecko", {})
            social_data = {
                "sentiment_up": cg.get("sentiment_up_pct"),
                "sentiment_down": cg.get("sentiment_down_pct"),
                "community_score": cg.get("community_score"),
                "twitter": cg.get("twitter"),
                "telegram": cg.get("telegram"),
            }

        return {"type": "social", "data": social_data}

    async def _analyze_technical(self, project: str, data: dict) -> dict[str, Any]:
        """Analyze technical aspects and audits."""
        tech_data = {}
        if "defillama" in data and "error" not in data.get("defillama", {}):
            dl = data["defillama"]
            tech_data = {
                "audits": dl.get("audits"),
                "audit_links": dl.get("audit_links"),
                "github": dl.get("github"),
                "chains": dl.get("chains"),
            }

        prompt = f"Project: {project}\n\nTechnical Data:\n{tech_data}"
        messages = [
            SystemMessage(content=TECHNICAL_PROMPT),
            HumanMessage(content=prompt),
        ]
        response = await self.llm.ainvoke(messages)
        return {"type": "technical", "content": response.content, "data": tech_data}

    @staticmethod
    def _summarize_data(data: dict) -> str:
        """Create a concise summary of raw data for LLM context."""
        parts = []
        for source, values in data.items():
            if isinstance(values, dict) and "error" not in values:
                summary = ", ".join(f"{k}={v}" for k, v in list(values.items())[:10])
                parts.append(f"[{source}] {summary}")
            elif isinstance(values, dict) and "error" in values:
                parts.append(f"[{source}] ERROR: {values['error']}")
        return "\n".join(parts)
