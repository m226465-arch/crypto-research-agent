"""Example: Compare multiple projects side by side."""

import asyncio
from crypto_research.agent import ResearchAgent


async def main():
    agent = ResearchAgent()

    # Compare DEX tokens
    result = await agent.compare(
        ["Uniswap", "SushiSwap", "PancakeSwap"],
        metrics=["tvl", "volume", "holders", "tokenomics"],
    )
    print(result["formatted"])


if __name__ == "__main__":
    asyncio.run(main())
