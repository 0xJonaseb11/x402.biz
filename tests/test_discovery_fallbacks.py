from decimal import Decimal
from unittest.mock import MagicMock

import httpx

from x402_biz.db.repositories.services import ServiceRepository
from x402_biz.discovery.bazaar import BazaarClient
from x402_biz.discovery.parser import catalog_item_matches_query, parse_manifest_resource
from x402_biz.discovery.well_known import manifest_candidates, origin_from_url, origins_from_urls
from x402_biz.models.discovery import ServiceCandidate

CATALOG_FIXTURE = {
    "resources": [
        {
            "serviceName": "Deep Research API",
            "description": "Research on DeFi topics",
            "resource": "https://example.com/deep-research",
            "quality": {"l30DaysTotalCalls": 3, "l30DaysUniquePayers": 2},
            "accepts": [
                {
                    "amount": "5000",
                    "network": "solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64",
                    "scheme": "exact",
                },
            ],
        },
    ]
}


def test_catalog_item_matches_query():
    item = CATALOG_FIXTURE["resources"][0]
    assert catalog_item_matches_query(item, "defi")
    assert not catalog_item_matches_query(item, "unrelated topic")


def test_parse_manifest_resource():
    resource = {
        "url": "https://api.example.com/v1/seller/research",
        "scheme": "exact",
        "network": "eip155:84532",
        "price": "$0.01",
        "description": "Research API",
    }
    candidate = parse_manifest_resource(resource, ["eip155:84532"])
    assert candidate is not None
    assert candidate.price_usdc == Decimal("0.010000")
    assert candidate.url == resource["url"]


def test_manifest_candidates_filters_network():
    manifest = {
        "version": 2,
        "resources": [
            {
                "url": "https://api.example.com/a",
                "scheme": "exact",
                "network": "eip155:84532",
                "price": "$0.01",
            },
            {
                "url": "https://api.example.com/b",
                "scheme": "exact",
                "network": "eip155:8453",
                "price": "$0.01",
            },
        ],
    }
    candidates = manifest_candidates(manifest, ["eip155:84532"])
    assert len(candidates) == 1
    assert candidates[0].network == "eip155:84532"


def test_origin_from_url():
    assert origin_from_url("https://api.example.com/v1/foo") == "https://api.example.com"
    assert origins_from_urls(
        ["https://api.example.com/a", "https://api.example.com/b"]
    ) == ["https://api.example.com"]


def test_service_repository_to_candidate():
    repo = ServiceRepository()
    candidate = repo.to_candidate(
        {
            "name": "Registry API",
            "url": "https://registry.example/api",
            "price_usdc": "1.500000",
            "network": "eip155:84532",
            "scheme": "exact",
            "reputation_score": 88.0,
        }
    )
    assert candidate.service == "Registry API"
    assert candidate.price_usdc == Decimal("1.500000")


def test_bazaar_falls_back_to_catalog(monkeypatch):
    client = BazaarClient(services=MagicMock())
    client._services.search_candidates.return_value = []
    client._services.list_matching.return_value = []

    def fake_get(url, params=None):
        request = httpx.Request("GET", url, params=params or {})
        if "search" in url:
            return httpx.Response(200, json={"resources": []}, request=request)
        if "resources" in url:
            return httpx.Response(200, json=CATALOG_FIXTURE, request=request)
        raise AssertionError(f"unexpected url {url}")

    monkeypatch.setattr(httpx.Client, "get", lambda self, url, params=None: fake_get(url, params))

    results = client.search(
        "defi",
        ["solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64"],
        "10",
    )
    assert len(results) == 1
    assert results[0].service == "Deep Research API"


def test_bazaar_falls_back_to_registry(monkeypatch, seller_disabled):
    registry_candidate = ServiceCandidate(
        service="Registry API",
        provider="Registry API",
        url="https://registry.example/api",
        price_usdc=Decimal("0.50"),
        network="eip155:84532",
        reputation_score=80.0,
    )
    services = MagicMock()
    services.search_candidates.return_value = [registry_candidate]
    services.list_matching.return_value = []

    client = BazaarClient(services=services)

    def fake_get(url, params=None):
        request = httpx.Request("GET", url)
        return httpx.Response(200, json={"resources": []}, request=request)

    monkeypatch.setattr(httpx.Client, "get", lambda self, url, params=None: fake_get(url, params))

    results = client.search("registry", ["eip155:84532"], "10")
    assert len(results) == 1
    assert results[0].url == "https://registry.example/api"


def test_bazaar_falls_back_to_well_known(monkeypatch, seller_env):
    services = MagicMock()
    services.search_candidates.return_value = []
    services.list_matching.return_value = []

    client = BazaarClient(services=services)

    def fake_get(url, params=None):
        request = httpx.Request("GET", url)
        if "discovery" in url:
            return httpx.Response(200, json={"resources": []}, request=request)
        if url.endswith("/.well-known/x402"):
            return httpx.Response(
                200,
                json={
                    "version": 2,
                    "resources": [
                        {
                            "url": "https://api.example.com/v1/seller/research",
                            "scheme": "exact",
                            "network": "eip155:84532",
                            "price": "$0.01",
                            "description": "Research",
                        }
                    ],
                },
                request=request,
            )
        raise AssertionError(f"unexpected url {url}")

    monkeypatch.setattr(httpx.Client, "get", lambda self, url, params=None: fake_get(url, params))

    results = client.search("research", ["eip155:84532"], "10")
    assert len(results) >= 1
    assert any(c.url == "https://api.example.com/v1/seller/research" for c in results)
