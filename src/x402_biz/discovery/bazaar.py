import logging
from typing import Any

import httpx

from x402_biz.config import get_settings
from x402_biz.db.repositories.services import ServiceRepository
from x402_biz.discovery.local import local_seller_candidates
from x402_biz.discovery.parser import catalog_item_matches_query, parse_resource
from x402_biz.discovery.ranking import rank_candidates
from x402_biz.discovery.well_known import fetch_well_known_candidates, origins_from_urls
from x402_biz.models.discovery import ServiceCandidate

logger = logging.getLogger(__name__)


class BazaarClient:
    def __init__(
        self,
        search_url: str | None = None,
        resources_url: str | None = None,
        timeout: float = 20.0,
        services: ServiceRepository | None = None,
    ) -> None:
        settings = get_settings()
        self._search_url = search_url or settings.bazaar_search_url
        self._resources_url = resources_url or settings.bazaar_resources_url
        self._search_limit = settings.bazaar_search_limit
        self._catalog_limit = settings.bazaar_catalog_limit
        self._registry_limit = settings.discovery_registry_limit
        self._timeout = timeout
        self._services = services or ServiceRepository()

    def search(
        self,
        query: str,
        preferred_networks: list[str],
        budget_usdc: str,
    ) -> list[ServiceCandidate]:
        from decimal import Decimal

        budget = Decimal(budget_usdc)
        seen_urls: set[str] = set()
        candidates: list[ServiceCandidate] = []

        sources = (
            lambda: self._from_semantic_search(query, preferred_networks),
            lambda: self._from_catalog(query, preferred_networks),
            lambda: self._from_registry(query, preferred_networks),
            lambda: self._from_well_known(query, preferred_networks),
        )
        for fetch in sources:
            try:
                batch = fetch()
            except Exception:
                logger.exception("discovery source failed query=%s", query)
                continue
            self._merge_candidates(candidates, batch, seen_urls)
            if candidates:
                break

        for local in local_seller_candidates(preferred_networks):
            if local.url not in seen_urls:
                seen_urls.add(local.url)
                candidates.append(local)

        from x402_biz.reputation.enrich import enrich_candidates

        ranked = rank_candidates(candidates, budget, preferred_networks)
        return enrich_candidates(ranked)

    def _merge_candidates(
        self,
        candidates: list[ServiceCandidate],
        batch: list[ServiceCandidate],
        seen_urls: set[str],
    ) -> None:
        for candidate in batch:
            if candidate.url in seen_urls:
                continue
            seen_urls.add(candidate.url)
            candidates.append(candidate)

    def _parse_items(
        self,
        items: list[dict[str, Any]],
        preferred_networks: list[str],
    ) -> list[ServiceCandidate]:
        candidates: list[ServiceCandidate] = []
        for item in items:
            parsed = parse_resource(item, preferred_networks)
            if parsed is not None:
                candidates.append(parsed)
        return candidates

    def _from_semantic_search(
        self, query: str, preferred_networks: list[str]
    ) -> list[ServiceCandidate]:
        params: dict[str, Any] = {"query": query, "limit": self._search_limit}
        with httpx.Client(timeout=self._timeout) as client:
            response = client.get(self._search_url, params=params)
            response.raise_for_status()
            payload = response.json()
        resources = payload.get("resources") or payload.get("items") or []
        return self._parse_items(resources, preferred_networks)

    def _from_catalog(self, query: str, preferred_networks: list[str]) -> list[ServiceCandidate]:
        params: dict[str, Any] = {"limit": self._catalog_limit}
        with httpx.Client(timeout=self._timeout) as client:
            response = client.get(self._resources_url, params=params)
            response.raise_for_status()
            payload = response.json()
        resources = payload.get("resources") or payload.get("items") or []
        filtered = [item for item in resources if catalog_item_matches_query(item, query)]
        return self._parse_items(filtered, preferred_networks)

    def _from_registry(
        self, query: str, preferred_networks: list[str]
    ) -> list[ServiceCandidate]:
        try:
            return self._services.search_candidates(
                query,
                preferred_networks,
                limit=self._registry_limit,
            )
        except Exception:
            logger.exception("services registry lookup failed query=%s", query)
            return []

    def _from_well_known(
        self, query: str, preferred_networks: list[str]
    ) -> list[ServiceCandidate]:
        settings = get_settings()
        seed_urls: list[str] = []
        if settings.x402_public_base_url:
            seed_urls.append(settings.x402_public_base_url)

        try:
            rows = self._services.list_matching(
                query,
                preferred_networks,
                limit=self._registry_limit,
            )
            seed_urls.extend(str(row.get("url") or "") for row in rows)
        except Exception:
            logger.debug("registry seed lookup failed for well-known", exc_info=True)

        origins = origins_from_urls(seed_urls)
        if not origins:
            return []
        return fetch_well_known_candidates(
            origins,
            preferred_networks,
            timeout=min(self._timeout, 10.0),
        )
