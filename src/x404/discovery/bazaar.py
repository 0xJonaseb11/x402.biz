import logging
from typing import Any

import httpx

from x404.config import get_settings
from x404.discovery.local import local_seller_candidates
from x404.discovery.parser import parse_resource
from x404.discovery.ranking import rank_candidates
from x404.models.discovery import ServiceCandidate

logger = logging.getLogger(__name__)


class BazaarClient:
    def __init__(self, search_url: str | None = None, timeout: float = 20.0) -> None:
        settings = get_settings()
        self._search_url = search_url or settings.bazaar_search_url
        self._limit = settings.bazaar_search_limit
        self._timeout = timeout

    def search(
        self,
        query: str,
        preferred_networks: list[str],
        budget_usdc: str,
    ) -> list[ServiceCandidate]:
        from decimal import Decimal

        params: dict[str, Any] = {"query": query, "limit": self._limit}
        budget = Decimal(budget_usdc)

        with httpx.Client(timeout=self._timeout) as client:
            response = client.get(self._search_url, params=params)
            response.raise_for_status()
            payload = response.json()

        resources = payload.get("resources") or payload.get("items") or []
        candidates: list[ServiceCandidate] = []
        seen_urls: set[str] = set()

        for item in resources:
            parsed = parse_resource(item, preferred_networks)
            if parsed is None or parsed.url in seen_urls:
                continue
            seen_urls.add(parsed.url)
            candidates.append(parsed)

        for local in local_seller_candidates(preferred_networks):
            if local.url not in seen_urls:
                seen_urls.add(local.url)
                candidates.append(local)

        from x404.reputation.enrich import enrich_candidates

        ranked = rank_candidates(candidates, budget, preferred_networks)
        return enrich_candidates(ranked)
