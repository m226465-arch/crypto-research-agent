"""Example: Custom analysis pipeline with specific data sources."""

import asyncio
from crypto_research.agent import ResearchAgent
from crypto_research.config import AgentConfig


async def main():
    # Custom config — aggressive risk model, skip social
    config = AgentConfig(
        llm={"model": "gpt-4o-mini", "temperature": 0.0},
        analysis={"risk_model": "aggressive", "include_social": False},
    )
    agent = ResearchAgent(config)

    # Research with on-chain focus
    result = await agent.research("Aave", focus=["defi", "onchain", "risk"])

    # Access raw data
    raw = result["raw_data"]
    if "defillama" in raw and "error" not in raw["defillama"]:
        tvl = raw["defillama"].get("tvl_usd", 0)
        print(f"TVL: ${tvl:,.0f}")

    # Access analysis
    analysis = result["analysis"]
    if "risk" in analysis:
        print(f"\nRisk Assessment:\n{analysis['risk']['content']}")


if __name__ == "__main__":
    asyncio.run(main())
