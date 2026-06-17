"""Compensating-action logic for failed tasks.

x402 `exact` settles on-chain at procurement time with no escrow, so an
automatic on-chain reversal is not possible. When verification fails (or an SLA
breach is detected) after a successful payment, we record an auditable refund
claim that marks the payment for follow-up and flags the provider.
"""

from dataclasses import dataclass
from typing import Any
from uuid import UUID

REASON_VERIFICATION_FAILED = "verification_failed"
REASON_SLA_BREACH = "sla_breach"


@dataclass(frozen=True)
class RefundDecision:
    refund: bool
    reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"refund": self.refund, "reason": self.reason}


def evaluate_refund(state: dict[str, Any]) -> RefundDecision:
    """Decide whether a settled payment warrants a refund claim."""
    payment = state.get("payment_receipt") or {}
    if not payment.get("success") or not payment.get("tx_signature"):
        return RefundDecision(refund=False)

    verification = state.get("verification_report")
    if verification is not None and not verification.get("passed"):
        return RefundDecision(refund=True, reason=REASON_VERIFICATION_FAILED)

    if state.get("sla_breach"):
        return RefundDecision(refund=True, reason=REASON_SLA_BREACH)

    return RefundDecision(refund=False)


def build_refund_claim(
    task_id: str | UUID,
    payment: dict[str, Any],
    reason: str,
) -> dict[str, Any]:
    return {
        "task_id": str(task_id),
        "amount_usdc": payment.get("amount_usdc"),
        "network": payment.get("network"),
        "scheme": payment.get("scheme") or "exact",
        "original_tx": payment.get("tx_signature"),
        "provider_url": payment.get("url"),
        "reason": reason,
        "status": "requested",
    }
