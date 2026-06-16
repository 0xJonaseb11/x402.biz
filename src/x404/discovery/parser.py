from decimal import Decimal
from typing import Any

from x404.models.discovery import ServiceCandidate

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
