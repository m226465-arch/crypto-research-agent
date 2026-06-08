"""Example: Research a single project."""

import asyncio
from crypto_research.agent import ResearchAgent


async def main():
    agent = ResearchAgent()

    # Full research
    result = await agent.research("Ethereum")
    print(result["formatted"])

    # Focused research
    result = await agent.research("AAVE", focus=["defi", "risk"])
    print(result["formatted"])

    # Save report
    from crypto_research.outputs import OutputFormatter
    from crypto_research.config import get_config
    formatter = OutputFormatter(get_config())
    path = formatter.save(result["formatted"], "AAVE", fmt="markdown")
    print(f"Saved to: {path}")


if __name__ == "__main__":
    asyncio.run(main())
