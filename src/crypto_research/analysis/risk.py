"""Risk scoring model — quantitative risk assessment."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class RiskScore:
    """Individual risk dimension score."""

    name: str
    score: float  # 1-10 (10 = highest risk)
    weight: float = 1.0
    factors: list[str] = field(default_factory=list)

    @property
    def level(self) -> str:
        if self.score <= 3:
            return "low"
        elif self.score <= 5:
            return "medium"
        elif self.score <= 7:
            return "high"
        return "critical"

    @property
    def weighted(self) -> float:
        return self.score * self.weight


@dataclass
class RiskAssessment:
    """Complete risk assessment for a project."""

    project: str
    scores: list[RiskScore] = field(default_factory=list)
    red_flags: list[str] = field(default_factory=list)
    positive_signals: list[str] = field(default_factory=list)

    @property
    def overall_score(self) -> float:
        if not self.scores:
            return 0.0
        total_weight = sum(s.weight for s in self.scores)
        if total_weight == 0:
            return 0.0
        return sum(s.weighted for s in self.scores) / total_weight

    @property
    def overall_level(self) -> str:
        score = self.overall_score
        if score <= 3:
            return "low"
        elif score <= 5:
            return "medium"
        elif score <= 7:
            return "high"
        return "critical"

    def to_dict(self) -> dict[str, Any]:
        return {
            "project": self.project,
            "overall_score": round(self.overall_score, 2),
            "overall_level": self.overall_level,
            "dimensions": [
                {
                    "name": s.name,
                    "score": round(s.score, 1),
                    "level": s.level,
                    "weight": s.weight,
                    "factors": s.factors,
                }
                for s in self.scores
            ],
            "red_flags": self.red_flags,
            "positive_signals": self.positive_signals,
        }


class RiskModel:
    """Quantitative risk scoring model."""

    # Default weights for different risk dimensions
    WEIGHTS = {
        "smart_contract": 1.5,
        "liquidity": 1.2,
        "team": 1.0,
        "tokenomics": 1.0,
        "regulatory": 0.8,
        "market": 0.7,
        "centralization": 1.0,
    }

    def __init__(self, model: str = "conservative"):
        """
        Args:
            model: Risk model type (conservative, balanced, aggressive)
        """
        self.model = model
        self._adjust_weights()

    def _adjust_weights(self):
        """Adjust weights based on model type."""
        if self.model == "conservative":
            # Conservative: penalize risk more heavily
            for k in self.WEIGHTS:
                self.WEIGHTS[k] *= 1.2
        elif self.model == "aggressive":
            # Aggressive: more tolerant of risk
            for k in self.WEIGHTS:
                self.WEIGHTS[k] *= 0.8

    def assess(self, project: str, data: dict[str, Any]) -> RiskAssessment:
        """
        Generate risk assessment from collected data.

        Args:
            project: Project name
            data: Raw data from DataCollector

        Returns:
            RiskAssessment with scores, red flags, and positive signals.
        """
        assessment = RiskAssessment(project=project)

        # Smart Contract Risk
        sc_score = self._assess_smart_contract(data)
        assessment.scores.append(sc_score)

        # Liquidity Risk
        liq_score = self._assess_liquidity(data)
        assessment.scores.append(liq_score)

        # Team Risk
        team_score = self._assess_team(data)
        assessment.scores.append(team_score)

        # Tokenomics Risk
        token_score = self._assess_tokenomics(data)
        assessment.scores.append(token_score)

        # Regulatory Risk
        reg_score = self._assess_regulatory(data)
        assessment.scores.append(reg_score)

        # Market Risk
        market_score = self._assess_market(data)
        assessment.scores.append(market_score)

        # Centralization Risk
        cent_score = self._assess_centralization(data)
        assessment.scores.append(cent_score)

        return assessment

    def _assess_smart_contract(self, data: dict) -> RiskScore:
        """Assess smart contract risk."""
        factors = []
        score = 5.0  # Default medium

        dl = data.get("defillama", {})
        if isinstance(dl, dict) and "error" not in dl:
            audits = dl.get("audits")
            audit_links = dl.get("audit_links", [])
            if audits == "0" or not audit_links:
                score += 2.0
                factors.append("No audits found")
            elif audit_links:
                score -= 1.5
                factors.append(f"Audited ({len(audit_links)} reports)")

        return RiskScore(
            name="Smart Contract",
            score=min(max(score, 1), 10),
            weight=self.WEIGHTS["smart_contract"],
            factors=factors,
        )

    def _assess_liquidity(self, data: dict) -> RiskScore:
        """Assess liquidity risk."""
        factors = []
        score = 5.0

        cg = data.get("coingecko", {})
        if isinstance(cg, dict) and "error" not in cg:
            volume = cg.get("total_volume_usd", 0) or 0
            mcap = cg.get("market_cap_usd", 0) or 0

            if mcap > 0:
                vol_mcap_ratio = volume / mcap
                if vol_mcap_ratio < 0.01:
                    score += 2.0
                    factors.append(f"Low volume/mcap ratio: {vol_mcap_ratio:.4f}")
                elif vol_mcap_ratio > 0.5:
                    score -= 1.0
                    factors.append(f"Healthy volume/mcap ratio: {vol_mcap_ratio:.2f}")

            if volume < 100_000:
                score += 1.5
                factors.append(f"Low 24h volume: ${volume:,.0f}")

        return RiskScore(
            name="Liquidity",
            score=min(max(score, 1), 10),
            weight=self.WEIGHTS["liquidity"],
            factors=factors,
        )

    def _assess_team(self, data: dict) -> RiskScore:
        """Assess team risk."""
        factors = []
        score = 5.0

        cg = data.get("coingecko", {})
        if isinstance(cg, dict) and "error" not in cg:
            dev_score = cg.get("developer_score")
            if dev_score and dev_score > 50:
                score -= 1.5
                factors.append(f"Active development (dev score: {dev_score})")
            elif dev_score and dev_score < 10:
                score += 1.5
                factors.append(f"Low development activity (dev score: {dev_score})")

            github = cg.get("github", [])
            if github:
                score -= 0.5
                factors.append(f"GitHub repos: {len(github)}")

        return RiskScore(
            name="Team",
            score=min(max(score, 1), 10),
            weight=self.WEIGHTS["team"],
            factors=factors,
        )

    def _assess_tokenomics(self, data: dict) -> RiskScore:
        """Assess tokenomics risk."""
        factors = []
        score = 5.0

        cg = data.get("coingecko", {})
        if isinstance(cg, dict) and "error" not in cg:
            circulating = cg.get("circulating_supply", 0) or 0
            total = cg.get("total_supply", 0) or 0
            max_supply = cg.get("max_supply")

            if total > 0:
                circ_ratio = circulating / total
                if circ_ratio < 0.1:
                    score += 2.0
                    factors.append(f"Low circulating supply: {circ_ratio:.1%} of total")
                elif circ_ratio > 0.8:
                    score -= 1.0
                    factors.append(f"High circulation: {circ_ratio:.1%} of total")

            if max_supply and total > max_supply:
                score += 1.0
                factors.append("Total supply exceeds max supply (inflationary)")

        return RiskScore(
            name="Tokenomics",
            score=min(max(score, 1), 10),
            weight=self.WEIGHTS["tokenomics"],
            factors=factors,
        )

    def _assess_regulatory(self, data: dict) -> RiskScore:
        """Assess regulatory risk."""
        factors = []
        score = 4.0  # Default slightly below medium

        # Basic check — if it's a known regulated category
        cg = data.get("coingecko", {})
        if isinstance(cg, dict) and "error" not in cg:
            categories = cg.get("categories", [])
            for cat in categories:
                cat_lower = cat.lower() if cat else ""
                if "privacy" in cat_lower:
                    score += 2.0
                    factors.append(f"Privacy coin category — higher regulatory risk")
                if "defi" in cat_lower:
                    score += 0.5
                    factors.append("DeFi — evolving regulatory landscape")

        return RiskScore(
            name="Regulatory",
            score=min(max(score, 1), 10),
            weight=self.WEIGHTS["regulatory"],
            factors=factors,
        )

    def _assess_market(self, data: dict) -> RiskScore:
        """Assess market risk."""
        factors = []
        score = 5.0

        cg = data.get("coingecko", {})
        if isinstance(cg, dict) and "error" not in cg:
            ath_change = cg.get("ath_change_pct", 0) or 0
            if ath_change < -90:
                score += 2.0
                factors.append(f"Down {abs(ath_change):.0f}% from ATH")
            elif ath_change < -50:
                score += 1.0
                factors.append(f"Down {abs(ath_change):.0f}% from ATH")

            change_30d = cg.get("price_change_30d", 0) or 0
            if abs(change_30d) > 50:
                score += 1.0
                factors.append(f"High volatility: {change_30d:+.1f}% in 30d")

        return RiskScore(
            name="Market",
            score=min(max(score, 1), 10),
            weight=self.WEIGHTS["market"],
            factors=factors,
        )

    def _assess_centralization(self, data: dict) -> RiskScore:
        """Assess centralization risk."""
        factors = []
        score = 5.0

        dl = data.get("defillama", {})
        if isinstance(dl, dict) and "error" not in dl:
            chains = dl.get("chains", [])
            if len(chains) == 1:
                score += 1.0
                factors.append(f"Single chain deployment: {chains[0]}")
            elif len(chains) > 3:
                score -= 1.0
                factors.append(f"Multi-chain: {len(chains)} chains")

        return RiskScore(
            name="Centralization",
            score=min(max(score, 1), 10),
            weight=self.WEIGHTS["centralization"],
            factors=factors,
        )
