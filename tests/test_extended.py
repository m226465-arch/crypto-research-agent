"""Tests for Crypto Research Agent — extended."""

import pytest
from crypto_research.config import AgentConfig
from crypto_research.analysis.risk import RiskModel, RiskScore, RiskAssessment


class TestRiskModel:
    """Tests for risk scoring model."""

    def test_default_model(self):
        model = RiskModel()
        assert model.model == "conservative"

    def test_risk_score_levels(self):
        assert RiskScore(name="test", score=2).level == "low"
        assert RiskScore(name="test", score=4).level == "medium"
        assert RiskScore(name="test", score=6).level == "high"
        assert RiskScore(name="test", score=8).level == "critical"

    def test_risk_score_weighted(self):
        score = RiskScore(name="test", score=5, weight=2.0)
        assert score.weighted == 10.0

    def test_risk_assessment_empty(self):
        assessment = RiskAssessment(project="Test")
        assert assessment.overall_score == 0.0
        assert assessment.overall_level == "low"

    def test_risk_assessment_calculation(self):
        assessment = RiskAssessment(project="Test")
        assessment.scores = [
            RiskScore(name="A", score=3, weight=1.0),
            RiskScore(name="B", score=7, weight=1.0),
        ]
        # (3*1.0 + 7*1.0) / 2.0 = 5.0
        assert assessment.overall_score == 5.0
        assert assessment.overall_level == "medium"

    def test_assess_empty_data(self):
        model = RiskModel()
        assessment = model.assess("TestProject", {})
        assert assessment.project == "TestProject"
        assert len(assessment.scores) == 7
        assert all(1 <= s.score <= 10 for s in assessment.scores)

    def test_assess_with_audits(self):
        model = RiskModel()
        data = {
            "defillama": {
                "audits": "3",
                "audit_links": ["https://audit1.pdf", "https://audit2.pdf"],
                "chains": ["Ethereum", "Arbitrum", "Polygon"],
            }
        }
        assessment = model.assess("TestProject", data)
        sc_score = next(s for s in assessment.scores if s.name == "Smart Contract")
        assert sc_score.score < 5  # Audited = lower risk

    def test_assess_no_audits(self):
        model = RiskModel()
        data = {
            "defillama": {
                "audits": "0",
                "audit_links": [],
            }
        }
        assessment = model.assess("TestProject", data)
        sc_score = next(s for s in assessment.scores if s.name == "Smart Contract")
        assert sc_score.score > 5  # No audits = higher risk

    def test_assessment_to_dict(self):
        assessment = RiskAssessment(project="Test")
        assessment.scores = [RiskScore(name="A", score=5)]
        assessment.red_flags = ["No audits"]
        assessment.positive_signals = ["Active development"]

        d = assessment.to_dict()
        assert d["project"] == "Test"
        assert "dimensions" in d
        assert d["red_flags"] == ["No audits"]


class TestOutputFormatter:
    """Tests for output formatting."""

    def test_json_serialization(self):
        from crypto_research.outputs import OutputFormatter
        import json

        config = AgentConfig()
        formatter = OutputFormatter(config)

        data = {
            "project": "Test",
            "nested": {"key": "value"},
            "list": [1, 2, 3],
            "none_val": None,
        }
        result = formatter.format(data, fmt="json")
        parsed = json.loads(result)
        assert parsed["project"] == "Test"

    def test_save_creates_file(self, tmp_path):
        from crypto_research.outputs import OutputFormatter

        config = AgentConfig()
        config.output.save_path = str(tmp_path)
        formatter = OutputFormatter(config)

        path = formatter.save("# Test Report", "TestProject", fmt="markdown")
        assert path.exists()
        assert path.read_text() == "# Test Report"


class TestMemory:
    """Tests for research memory (ChromaDB)."""

    @pytest.fixture
    def memory(self, tmp_path):
        try:
            from crypto_research.memory import ResearchMemory
            return ResearchMemory(path=str(tmp_path / "memory"), collection="test")
        except ImportError:
            pytest.skip("chromadb not available")

    def test_store_and_search(self, memory):
        memory.store("Ethereum", {"content": "ETH is a smart contract platform"})
        results = memory.search("smart contract")
        assert len(results) > 0
        assert "Ethereum" in results[0]["metadata"]["project"]

    def test_list_projects(self, memory):
        memory.store("Ethereum", {"content": "ETH report"})
        memory.store("Bitcoin", {"content": "BTC report"})
        projects = memory.list_projects()
        names = [p["project"] for p in projects]
        assert "Ethereum" in names
        assert "Bitcoin" in names

    def test_get_history(self, memory):
        memory.store("ETH", {"content": "Report 1"})
        memory.store("ETH", {"content": "Report 2"})
        history = memory.get_history("ETH")
        assert len(history) == 2


class TestRateLimiter:
    """Tests for rate limiter utility."""

    @pytest.mark.asyncio
    async def test_rate_limiter_timing(self):
        import time
        from crypto_research.utils import RateLimiter

        limiter = RateLimiter(calls_per_minute=60)  # 1 per second
        start = time.monotonic()
        await limiter.wait()
        await limiter.wait()
        elapsed = time.monotonic() - start
        assert elapsed >= 0.9  # Should wait ~1 second between calls
