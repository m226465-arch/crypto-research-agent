"""Tests for Crypto Research Agent."""

from crypto_research.config import AgentConfig


def test_default_config():
    """Test default configuration creation."""
    config = AgentConfig()
    assert config.llm.provider == "openai"
    assert config.llm.model == "gpt-4o"
    assert config.llm.temperature == 0.1
    assert config.analysis.risk_model == "conservative"
    assert config.output.default_format == "markdown"


def test_config_load_missing_file():
    """Test config load with missing file returns defaults."""
    config = AgentConfig.load("/nonexistent/path.yaml")
    assert config.llm.provider == "openai"


def test_config_load_yaml(tmp_path):
    """Test config load from YAML file."""
    yaml_content = """
llm:
  provider: anthropic
  model: claude-sonnet-4-20250514
  temperature: 0.2

analysis:
  risk_model: aggressive
"""
    config_file = tmp_path / "config.yaml"
    config_file.write_text(yaml_content)

    config = AgentConfig.load(str(config_file))
    assert config.llm.provider == "anthropic"
    assert config.llm.model == "claude-sonnet-4-20250514"
    assert config.analysis.risk_model == "aggressive"


def test_output_formatter_json():
    """Test JSON output formatting."""
    from crypto_research.outputs import OutputFormatter

    config = AgentConfig()
    formatter = OutputFormatter(config)

    data = {"project": "Test", "report": {"content": "Test report"}}
    result = formatter.format(data, fmt="json")

    import json
    parsed = json.loads(result)
    assert parsed["project"] == "Test"


def test_output_formatter_markdown():
    """Test Markdown output formatting."""
    from crypto_research.outputs import OutputFormatter

    config = AgentConfig()
    formatter = OutputFormatter(config)

    data = {"project": "Ethereum", "report": {"content": "## Summary\nETH is good."}}
    result = formatter.format(data, fmt="markdown")

    assert "# 🔍 Crypto Research Report: Ethereum" in result
    assert "## Summary" in result


def test_rate_limiter():
    """Test rate limiter."""
    from crypto_research.utils import RateLimiter

    limiter = RateLimiter(calls_per_minute=60)
    assert limiter.delay == 1.0


def test_truncate():
    """Test text truncation."""
    from crypto_research.utils import truncate

    assert truncate("hello", 10) == "hello"
    assert truncate("hello world", 8) == "hello..."
