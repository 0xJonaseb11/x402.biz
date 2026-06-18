from decimal import Decimal
from typing import Any

from x402_biz.reputation.keys import DEFAULT_SCORE


def initial_metrics() -> dict[str, Any]:
    return {
        "completed": 0,
        "failed": 0,
        "verification_passed": 0,
        "verification_failed": 0,
        "total_spend_usdc": "0",
    }


def apply_outcome(
    metrics: dict[str, Any],
    *,
    success: bool,
    verification_passed: bool,
    price_usdc: Decimal,
) -> dict[str, Any]:
    updated = dict(metrics)
    if success:
        updated["completed"] = int(updated.get("completed", 0)) + 1
        if verification_passed:
            updated["verification_passed"] = int(updated.get("verification_passed", 0)) + 1
    else:
        updated["failed"] = int(updated.get("failed", 0)) + 1
        if not verification_passed:
            updated["verification_failed"] = int(updated.get("verification_failed", 0)) + 1

    prior = Decimal(str(updated.get("total_spend_usdc", "0")))
    updated["total_spend_usdc"] = str(prior + price_usdc)
    return updated


def calculate_score(metrics: dict[str, Any]) -> float:
    completed = int(metrics.get("completed", 0))
    failed = int(metrics.get("failed", 0))
    total = completed + failed
    if total == 0:
        return DEFAULT_SCORE

    delivery_rate = completed / total
    ver_pass = int(metrics.get("verification_passed", 0))
    verification_rate = ver_pass / total if total else 0.0

    score = 100.0 * (0.55 * delivery_rate + 0.45 * verification_rate)
    return round(max(0.0, min(100.0, score)), 2)
