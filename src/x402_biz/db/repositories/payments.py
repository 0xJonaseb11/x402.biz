from decimal import Decimal
from typing import Any
from uuid import UUID

from x402_biz.db.client import get_supabase


class PaymentRepository:
    def __init__(self) -> None:
        self._db = get_supabase()

    def create(
        self,
        task_id: UUID,
        receipt: dict[str, Any],
        quote: dict[str, Any] | None = None,
        provider: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        amount = receipt.get("amount_usdc") or (quote or {}).get("price_usdc", "0")
        row = {
            "task_id": str(task_id),
            "network": receipt.get("network") or (quote or {}).get("network", ""),
            "scheme": receipt.get("scheme") or (quote or {}).get("scheme", "exact"),
            "amount_usdc": str(amount),
            "asset": (provider or {}).get("asset"),
            "pay_to": (provider or {}).get("pay_to"),
            "settlement_response": receipt.get("settlement"),
            "tx_signature": receipt.get("tx_signature"),
            "status": "settled" if receipt.get("success") else "failed",
        }
        result = self._db.table("payments").insert(row).execute()
        payment = result.data[0]

        tx = receipt.get("tx_signature")
        if tx:
            self._db.table("transactions").insert(
                {
                    "payment_id": payment["id"],
                    "network": row["network"],
                    "tx_signature": tx,
                    "metadata": {"source": "x402_buyer"},
                }
            ).execute()

        return payment

    def mark_refund_requested(
        self,
        task_id: UUID,
        reason: str,
    ) -> dict[str, Any] | None:
        result = (
            self._db.table("payments")
            .update({"status": "refund_requested"})
            .eq("task_id", str(task_id))
            .eq("status", "settled")
            .execute()
        )
        rows = (result.data if result is not None else None) or []
        if not rows:
            return None

        payment = rows[0]
        self._db.table("transactions").insert(
            {
                "payment_id": payment["id"],
                "network": payment.get("network", ""),
                "tx_signature": payment.get("tx_signature") or "",
                "metadata": {"source": "refund_claim", "reason": reason},
            }
        ).execute()
        return payment

    def get_by_task(self, task_id: UUID) -> dict[str, Any] | None:
        result = (
            self._db.table("payments")
            .select("*")
            .eq("task_id", str(task_id))
            .order("created_at", desc=True)
            .limit(1)
            .maybe_single()
            .execute()
        )
        if result is None:
            return None
        return result.data

    def sum_settled_last_24h(self) -> Decimal:
        from datetime import UTC, datetime, timedelta

        since = (datetime.now(UTC) - timedelta(hours=24)).isoformat()
        result = (
            self._db.table("payments")
            .select("amount_usdc")
            .eq("status", "settled")
            .gte("created_at", since)
            .execute()
        )
        rows = (result.data if result is not None else None) or []
        return sum((Decimal(str(row["amount_usdc"])) for row in rows), Decimal("0"))
