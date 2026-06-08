"""Core research agent — orchestrates data collection, analysis, and output."""

from __future__ import annotations

import asyncio
from typing import Any, Optional

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from crypto_research.config import AgentConfig, get_config
from crypto_research.data import DataCollector
from crypto_research.analysis import AnalysisEngine
from crypto_research.outputs import OutputFormatter


SYSTEM_PROMPT = """You are a senior crypto research analyst. Your job is to produce
comprehensive, objective, and structured research reports on cryptocurrency projects.

Key principles:
- Data-driven: every claim must be backed by on-chain data or verifiable sources
- Risk-aware: always highlight risks, red flags, and concerns
- Structured: follow the report template consistently
- Objective: no shilling, no FUD — balanced analysis
- Actionable: clear conclusion with confidence level

Report structure:
1. Executive Summary (2-3 sentences)
2. Project Overview (what, who, when)
3. Tokenomics (supply, distribution, vesting, utility)
4. Technical Analysis (architecture, smart contracts, audits)
5. On-Chain Metrics (TVL, volume, holders, whale activity)
6. Team & Partners (background, track record, partnerships)
7. Risk Assessment (smart contract, regulatory, market, team)
8. Social & Community (sentiment, engagement, growth)
9. Conclusion (bull/bear case, confidence score 1-10)
"""


class ResearchAgent:
    """Main research agent that coordinates all research activities."""

    def __init__(self, config: Optional[AgentConfig] = None):
        self.config = config or get_config()
        self.llm = self._init_llm()
        self.collector = DataCollector(self.config)
        self.analyzer = AnalysisEngine(self.config)
        self.formatter = OutputFormatter(self.config)

    def _init_llm(self) -> ChatOpenAI:
        """Initialize the LLM based on config."""
        api_key = self.config.llm.get_api_key()
        return ChatOpenAI(
            model=self.config.llm.model,
            temperature=self.config.llm.temperature,
            max_tokens=self.config.llm.max_tokens,
            api_key=api_key,
        )

    async def research(
        self,
        project: str,
        focus: Optional[list[str]] = None,
        output_format: str = "markdown",
    ) -> dict[str, Any]:
        """
        Conduct deep research on a crypto project.

        Args:
            project: Project name or token symbol (e.g., "Ethereum", "AAVE")
            focus: Specific areas to focus on (e.g., ["defi", "risk", "tokenomics"])
            output_format: Output format ("markdown", "json", "terminal")

        Returns:
            Research results with report, data, and metadata.
        """
        # Phase 1: Data Collection
        raw_data = await self.collector.collect(project, focus=focus)

        # Phase 2: Analysis
        analysis = await self.analyzer.analyze(project, raw_data, focus=focus)

        # Phase 3: Report Generation
        report = await self._generate_report(project, raw_data, analysis)

        # Phase 4: Format Output
        formatted = self.formatter.format(report, fmt=output_format)

        return {
            "project": project,
            "report": report,
            "formatted": formatted,
            "raw_data": raw_data,
            "analysis": analysis,
            "format": output_format,
        }

    async def compare(
        self,
        projects: list[str],
        metrics: Optional[list[str]] = None,
        output_format: str = "markdown",
    ) -> dict[str, Any]:
        """
        Compare multiple crypto projects side by side.

        Args:
            projects: List of project names to compare
            metrics: Specific metrics to compare (default: all)
            output_format: Output format

        Returns:
            Comparison results with individual reports and comparison table.
        """
        results = []
        for project in projects:
            result = await self.research(project, output_format="json")
            results.append(result)

        comparison = await self._generate_comparison(results, metrics)
        formatted = self.formatter.format(comparison, fmt=output_format)

        return {
            "projects": projects,
            "comparison": comparison,
            "formatted": formatted,
            "individual_results": results,
        }

    async def _generate_report(
        self, project: str, raw_data: dict, analysis: dict
    ) -> dict[str, Any]:
        """Generate structured report using LLM."""
        prompt = f"""Generate a comprehensive crypto research report for: {project}

RAW DATA:
{self._format_data_for_llm(raw_data)}

ANALYSIS:
{self._format_data_for_llm(analysis)}

Follow the standard report structure. Be specific with numbers and data points.
Include a confidence score (1-10) in the conclusion."""

        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ]

        response = await self.llm.ainvoke(messages)

        return {
            "project": project,
            "content": response.content,
            "data_sources": list(raw_data.keys()),
            "analysis_points": list(analysis.keys()),
        }

    async def _generate_comparison(
        self, results: list[dict], metrics: Optional[list[str]]
    ) -> dict[str, Any]:
        """Generate comparison report across projects."""
        summaries = []
        for r in results:
            summaries.append(f"## {r['project']}\n{r['report']['content'][:2000]}")

        prompt = f"""Compare these crypto projects and generate a comparison report.
Focus on: {', '.join(metrics) if metrics else 'all key metrics'}

{chr(10).join(summaries)}

Generate a comparison table and analysis. Highlight key differences and relative strengths/weaknesses."""

        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ]

        response = await self.llm.ainvoke(messages)

        return {
            "content": response.content,
            "projects": [r["project"] for r in results],
            "metrics": metrics or ["all"],
        }

    @staticmethod
    def _format_data_for_llm(data: dict) -> str:
        """Format data dict into readable string for LLM context."""
        parts = []
        for key, value in data.items():
            if isinstance(value, dict):
                inner = "\n".join(f"  - {k}: {v}" for k, v in value.items())
                parts.append(f"### {key}\n{inner}")
            elif isinstance(value, list):
                items = "\n".join(f"  - {item}" for item in value[:20])
                parts.append(f"### {key}\n{items}")
            else:
                parts.append(f"### {key}\n{value}")
        return "\n\n".join(parts)
