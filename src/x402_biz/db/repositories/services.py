from decimal import Decimal
from typing import Any

from x402_biz.db.client import get_supabase
from x402_biz.models.discovery import ServiceCandidate


class ServiceRepository:
    def __init__(self) -> None:
        self._db = get_supabase()

    def list_matching(
        self,
        query: str,
        preferred_networks: list[str],
        *,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        request = self._db.table("services").select("*")
        if preferred_networks:
            request = request.in_("network", preferred_networks)
        trimmed = query.strip()
        if trimmed:
            pattern = f"%{trimmed}%"
            request = request.or_(
                f"name.ilike.{pattern},description.ilike.{pattern},url.ilike.{pattern}"
            )
        result = request.limit(limit).execute()
        return result.data or []

    def to_candidate(self, row: dict[str, Any]) -> ServiceCandidate:
        return ServiceCandidate(
            service=row["name"],
            provider=row["name"],
            url=row["url"],
            price_usdc=Decimal(str(row.get("price_usdc") or "0")),
            network=str(row.get("network") or ""),
            scheme=str(row.get("scheme") or "exact"),
            reputation_score=float(row.get("reputation_score") or 75.0),
            description=row.get("description"),
            input_schema=row.get("input_schema"),
            output_schema=row.get("output_schema"),
        )

    def search_candidates(
        self,
        query: str,
        preferred_networks: list[str],
        *,
        limit: int = 20,
    ) -> list[ServiceCandidate]:
        return [
            self.to_candidate(row)
            for row in self.list_matching(query, preferred_networks, limit=limit)
            if row.get("url") and row.get("network")
        ]
