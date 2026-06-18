import logging
from urllib.parse import urlparse

import httpx

from x402_biz.discovery.parser import parse_manifest_resource
from x402_biz.models.discovery import ServiceCandidate

logger = logging.getLogger(__name__)


def origin_from_url(url: str) -> str | None:
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        return None
    return f"{parsed.scheme}://{parsed.netloc}"


def origins_from_urls(urls: list[str]) -> list[str]:
    seen: set[str] = set()
    origins: list[str] = []
    for url in urls:
        origin = origin_from_url(url)
        if origin and origin not in seen:
            seen.add(origin)
            origins.append(origin)
    return origins


def fetch_manifest(origin: str, client: httpx.Client, timeout: float) -> dict | None:
    url = f"{origin.rstrip('/')}/.well-known/x402"
    try:
        response = client.get(url)
        if response.status_code != 200:
            return None
        payload = response.json()
        if isinstance(payload, dict):
            return payload
    except Exception:
        logger.debug("well-known fetch failed origin=%s", origin, exc_info=True)
    return None


def manifest_candidates(
    manifest: dict,
    preferred_networks: list[str],
) -> list[ServiceCandidate]:
    resources = manifest.get("resources") or []
    candidates: list[ServiceCandidate] = []
    for resource in resources:
        if not isinstance(resource, dict):
            continue
        parsed = parse_manifest_resource(resource, preferred_networks)
        if parsed is not None:
            candidates.append(parsed)
    return candidates


def fetch_well_known_candidates(
    origins: list[str],
    preferred_networks: list[str],
    *,
    timeout: float = 10.0,
) -> list[ServiceCandidate]:
    candidates: list[ServiceCandidate] = []
    seen_urls: set[str] = set()

    with httpx.Client(timeout=timeout) as client:
        for origin in origins:
            manifest = fetch_manifest(origin, client, timeout)
            if manifest is None:
                continue
            for candidate in manifest_candidates(manifest, preferred_networks):
                if candidate.url in seen_urls:
                    continue
                seen_urls.add(candidate.url)
                candidates.append(candidate)

    return candidates
