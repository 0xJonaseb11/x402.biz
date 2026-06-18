from decimal import Decimal
from typing import Any

from x402_biz.db.repositories.reputation import ReputationRepository
from x402_biz.models.reputation import ReputationRecord
from x402_biz.reputation.keys import provider_key
from x402_biz.reputation.scoring import (
    apply_outcome,
    calculate_score,
    initial_metrics,
)


class ReputationAgent:
    def __init__(self, repo: ReputationRepository | None = None) -> None:
        self._repo = repo or ReputationRepository()

    def record_outcome(
        self,
        *,
        provider_url: str,
        network: str,
        success: bool,
        verification_passed: bool,
        price_usdc: Decimal,
    ) -> ReputationRecord:
        key = provider_key(provider_url)
        row = self._repo.get(key)
        metrics = row.get("metrics") if row else initial_metrics()
        networks = list(row.get("networks") or []) if row else []

        metrics = apply_outcome(
            metrics,
            success=success,
            verification_passed=verification_passed,
            price_usdc=price_usdc,
        )
        if network and network not in networks:
            networks.append(network)

        sample_size = int(metrics.get("completed", 0)) + int(metrics.get("failed", 0))
        score = calculate_score(metrics)
        saved = self._repo.upsert(
            provider_key=key,
            score=score,
            sample_size=sample_size,
            networks=networks,
            metrics=metrics,
        )
        return self._to_record(key, saved)

    def get(self, provider_url: str) -> ReputationRecord | None:
        row = self._repo.get(provider_key(provider_url))
        if row is None:
            return None
        return self._to_record(row["provider_key"], row)

    def blend_score(self, provider_url: str, catalog_score: float) -> float:
        row = self._repo.get(provider_key(provider_url))
        if row is None:
            return catalog_score
        stored = float(row["score"])
        return round(0.6 * stored + 0.4 * catalog_score, 2)

    def _to_record(self, key: str, row: dict[str, Any]) -> ReputationRecord:
        return ReputationRecord(
            provider=key,
            score=float(row["score"]),
            sample_size=int(row["sample_size"]),
            networks=list(row.get("networks") or []),
            metrics=dict(row.get("metrics") or {}),
        )


_agent: ReputationAgent | None = None


def get_reputation_agent() -> ReputationAgent:
    global _agent
    if _agent is None:
        _agent = ReputationAgent()
    return _agent
