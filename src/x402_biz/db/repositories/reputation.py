from typing import Any

from x402_biz.db.client import get_supabase


class ReputationRepository:
    def __init__(self) -> None:
        self._db = get_supabase()

    def get(self, provider_key: str) -> dict[str, Any] | None:
        result = (
            self._db.table("reputation")
            .select("*")
            .eq("provider_key", provider_key)
            .maybe_single()
            .execute()
        )
        if result is None:
            return None
        return result.data

    def get_many(self, provider_keys: list[str]) -> dict[str, dict[str, Any]]:
        if not provider_keys:
            return {}
        result = (
            self._db.table("reputation")
            .select("*")
            .in_("provider_key", provider_keys)
            .execute()
        )
        if result is None:
            return {}
        rows = result.data or []
        return {row["provider_key"]: row for row in rows}

    def upsert(
        self,
        *,
        provider_key: str,
        score: float,
        sample_size: int,
        networks: list[str],
        metrics: dict[str, Any],
    ) -> dict[str, Any]:
        row = {
            "provider_key": provider_key,
            "score": score,
            "sample_size": sample_size,
            "networks": networks,
            "metrics": metrics,
        }
        result = (
            self._db.table("reputation")
            .upsert(row, on_conflict="provider_key")
            .execute()
        )
        if result is None or not result.data:
            raise RuntimeError("reputation upsert returned no data")
        return result.data[0]
