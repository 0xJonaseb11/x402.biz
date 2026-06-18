from decimal import Decimal
from typing import Any

from x402_biz.models.discovery import ServiceCandidate

USDC_DECIMALS = Decimal("1000000")


def parse_amount_usdc(amount: str | int) -> Decimal:
    return (Decimal(str(amount)) / USDC_DECIMALS).quantize(Decimal("0.000001"))


def resource_url(item: dict[str, Any]) -> str:
    resource = item.get("resource")
    if isinstance(resource, str):
        return resource
    if isinstance(resource, dict):
        return str(resource.get("url") or "")
    return ""


def reputation_from_quality(item: dict[str, Any]) -> float:
    quality = item.get("quality") or {}
    calls = float(quality.get("l30DaysTotalCalls") or 0)
    payers = float(quality.get("l30DaysUniquePayers") or 0)
    if calls == 0 and payers == 0:
        return 70.0
    score = min(100.0, 50.0 + calls * 5.0 + payers * 10.0)
    return round(score, 2)


def pick_accept(
    accepts: list[dict[str, Any]], preferred_networks: list[str]
) -> dict[str, Any] | None:
    if not accepts:
        return None

    exact = [a for a in accepts if a.get("scheme") == "exact"]
    pool = exact or accepts

    if preferred_networks:
        matched = [a for a in pool if a.get("network") in preferred_networks]
        if not matched:
            return None
        pool = matched

    pool.sort(key=lambda a: int(a.get("amount") or 0))
    return pool[0]


def catalog_item_matches_query(item: dict[str, Any], query: str) -> bool:
    trimmed = query.strip()
    if not trimmed:
        return True
    needle = trimmed.lower()
    haystack = " ".join(
        [
            str(item.get("serviceName") or ""),
            str(item.get("description") or ""),
            resource_url(item),
        ]
    ).lower()
    return needle in haystack


def parse_price_usdc(value: str | int | float) -> Decimal:
    text = str(value).strip()
    if text.startswith("$"):
        return Decimal(text.removeprefix("$")).quantize(Decimal("0.000001"))
    return parse_amount_usdc(text)


def parse_manifest_resource(
    resource: dict[str, Any], preferred_networks: list[str]
) -> ServiceCandidate | None:
    url = str(resource.get("url") or "")
    network = str(resource.get("network") or "")
    scheme = str(resource.get("scheme") or "exact")
    if not url or not network:
        return None
    if preferred_networks and network not in preferred_networks:
        return None
    if scheme != "exact":
        return None

    price_raw = resource.get("price") or resource.get("amount") or "0"
    name = str(resource.get("description") or resource.get("name") or url)

    return ServiceCandidate(
        service=name,
        provider=name,
        url=url,
        price_usdc=parse_price_usdc(price_raw),
        network=network,
        scheme=scheme,
        reputation_score=75.0,
        description=resource.get("description"),
        output_schema=resource.get("outputSchema"),
    )


def parse_resource(item: dict[str, Any], preferred_networks: list[str]) -> ServiceCandidate | None:
    accept = pick_accept(item.get("accepts") or [], preferred_networks)
    url = resource_url(item)
    if accept is None or not url:
        return None

    bazaar = (item.get("extensions") or {}).get("bazaar") or {}
    schema = bazaar.get("schema") or {}
    info = bazaar.get("info") or {}

    name = item.get("serviceName") or item.get("description") or url

    return ServiceCandidate(
        service=name,
        provider=name,
        url=url,
        price_usdc=parse_amount_usdc(accept.get("amount", "0")),
        asset=accept.get("asset"),
        network=str(accept.get("network") or ""),
        scheme=str(accept.get("scheme") or "exact"),
        reputation_score=reputation_from_quality(item),
        description=item.get("description"),
        input_schema=schema.get("properties", {}).get("input"),
        output_schema=schema.get("properties", {}).get("output") or info.get("output"),
    )
