"""Configuration management for Crypto Research Agent."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

import yaml
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()


class LLMConfig(BaseModel):
    """LLM provider configuration."""

    provider: str = "openai"
    model: str = "gpt-4o"
    temperature: float = 0.1
    max_tokens: int = 4000
    api_key: Optional[str] = None

    def get_api_key(self) -> str:
        if self.api_key:
            return self.api_key
        env_map = {
            "openai": "OPENAI_API_KEY",
            "anthropic": "ANTHROPIC_API_KEY",
            "openrouter": "OPENROUTER_API_KEY",
        }
        env_var = env_map.get(self.provider, "OPENAI_API_KEY")
        key = os.getenv(env_var)
        if not key:
            raise ValueError(f"Missing API key. Set {env_var} in .env or config.yaml")
        return key


class DataSourceConfig(BaseModel):
    """Data source configuration."""

    enabled: bool = True
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    rate_limit: int = 10  # requests per minute


class AnalysisConfig(BaseModel):
    """Analysis engine configuration."""

    risk_model: str = "conservative"  # conservative, balanced, aggressive
    min_confidence: float = 0.7
    max_tokens: int = 4000
    include_social: bool = True
    include_onchain: bool = True
    include_audits: bool = True


class OutputConfig(BaseModel):
    """Output configuration."""

    default_format: str = "markdown"  # markdown, json, terminal
    save_path: str = "./reports"
    include_charts: bool = False


class AgentConfig(BaseModel):
    """Root configuration."""

    llm: LLMConfig = Field(default_factory=LLMConfig)
    data_sources: dict[str, DataSourceConfig] = Field(default_factory=dict)
    analysis: AnalysisConfig = Field(default_factory=AnalysisConfig)
    output: OutputConfig = Field(default_factory=OutputConfig)

    @classmethod
    def load(cls, config_path: Optional[str] = None) -> "AgentConfig":
        """Load config from YAML file with env var substitution."""
        path = Path(config_path) if config_path else Path("config.yaml")
        if not path.exists():
            return cls()

        with open(path) as f:
            raw = f.read()

        # Substitute ${ENV_VAR} patterns
        import re
        def _sub(match: re.Match) -> str:
            var = match.group(1)
            return os.getenv(var, match.group(0))

        raw = re.sub(r"\$\{(\w+)\}", _sub, raw)
        data = yaml.safe_load(raw) or {}
        return cls(**data)


def get_config(config_path: Optional[str] = None) -> AgentConfig:
    """Get or create configuration singleton."""
    return AgentConfig.load(config_path)
