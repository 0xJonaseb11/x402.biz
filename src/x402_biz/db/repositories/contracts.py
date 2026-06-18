from typing import Any
from uuid import UUID

from x402_biz.db.client import get_supabase


class ContractRepository:
    def __init__(self) -> None:
        self._db = get_supabase()

    def create_from_quote(
        self,
        task_id: UUID,
        quote: dict[str, Any],
        *,
        intent: str | None = None,
        provider: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        existing = self.get_by_task(task_id)
        if existing is not None:
            return existing

        scope: dict[str, Any] = {
            "intent": intent,
            "provider": quote.get("provider"),
            "scheme": quote.get("scheme"),
            "rank_score": quote.get("rank_score"),
        }
        if provider:
            scope["service"] = provider.get("service")
            scope["input_schema"] = provider.get("input_schema")
            scope["output_schema"] = provider.get("output_schema")

        row = {
            "task_id": str(task_id),
            "provider_url": quote["url"],
            "price_usdc": str(quote["price_usdc"]),
            "network": quote["network"],
            "scope": scope,
            "sla": {"scheme": quote.get("scheme", "exact")},
        }
        result = self._db.table("contracts").insert(row).execute()
        return result.data[0]

    def get_by_task(self, task_id: UUID) -> dict[str, Any] | None:
        result = (
            self._db.table("contracts")
            .select("*")
            .eq("task_id", str(task_id))
            .order("signed_at", desc=True)
            .limit(1)
            .maybe_single()
            .execute()
        )
        if result is None:
            return None
        return result.data
