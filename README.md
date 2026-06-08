# 🔍 Crypto Research Agent

An autonomous AI agent that performs deep research on crypto projects — scanning whitepapers, analyzing on-chain metrics, reviewing audit reports, and delivering structured investment-grade analysis.

## Features

- **Whitepaper Analysis** — Extract and summarize key technical details, tokenomics, team credibility
- **On-Chain Metrics** — TVL, volume, holder distribution, whale activity, contract interactions
- **Audit Report Parsing** — Parse security audit reports from Certik, SlowMist, OpenZeppelin, etc.
- **Social Sentiment** — Twitter/Telegram/Discord sentiment analysis and engagement metrics
- **Multi-Source Data Aggregation** — CoinGecko, DeFiLlama, Dune Analytics, Etherscan, etc.
- **Structured Output** — Markdown reports, JSON data, terminal dashboards
- **Memory & Comparison** — Persistent research database for project comparison over time

## Architecture

```
┌─────────────────────────────────────────────┐
│              Research Agent (LangChain)      │
├─────────────┬───────────────┬───────────────┤
│  Data Layer │ Analysis Layer│ Output Layer  │
│             │               │               │
│ • On-chain  │ • Tokenomics  │ • Markdown    │
│ • Whitepaper│ • Risk Score  │ • JSON        │
│ • Audit     │ • Technical   │ • Terminal    │
│ • Social    │ • Sentiment   │ • Comparison  │
│ • Market    │ • Team/Partner│               │
└─────────────┴───────────────┴───────────────┘
         │
    ┌────┴────┐
    │ ChromaDB│ (persistent memory)
    └─────────┘
```

## Quick Start

```bash
# Install
pip install -e .

# Set API keys
cp .env.example .env
# Edit .env with your keys

# Research a project
crypto-research research "Ethereum"

# Research with specific focus
crypto-research research "Aave" --focus defi,risk --output markdown

# Compare projects
crypto-research compare "Uniswap" "SushiSwap" "PancakeSwap"

# View past research
crypto-research list
crypto-research show "Ethereum"
```

## Configuration

```yaml
# config.yaml
llm:
  provider: openai  # openai, anthropic, openrouter
  model: gpt-4o
  temperature: 0.1

data_sources:
  coingecko:
    enabled: true
    api_key: ${COINGECKO_API_KEY}
  etherscan:
    enabled: true
    api_key: ${ETHERSCAN_API_KEY}
  defillama:
    enabled: true
  dune:
    enabled: false
    api_key: ${DUNE_API_KEY}

analysis:
  risk_model: conservative  # conservative, balanced, aggressive
  min_confidence: 0.7
  max_tokens: 4000

output:
  default_format: markdown
  save_path: ./reports
```

## Modules

| Module | Description |
|--------|-------------|
| `agents/` | Core agent logic, tools, chains |
| `data/` | Data source connectors and parsers |
| `analysis/` | Analysis engines (risk, tokenomics, technical) |
| `outputs/` | Report formatters and exporters |
| `utils/` | Helpers, rate limiting, caching |

## Development

```bash
# Setup dev environment
pip install -e ".[dev]"

# Run tests
pytest tests/ -v

# Lint
ruff check src/
ruff format src/
```

## License

MIT
