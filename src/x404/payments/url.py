from urllib.parse import quote


def build_procurement_url(url: str, intent: str) -> str:
    if "/v1/seller/research" in url and "query=" not in url:
        query = (intent or "research").strip()
        sep = "&" if "?" in url else "?"
        return f"{url}{sep}query={quote(query)}"
    return url


def payment_failure_detail(settlement: dict | None) -> str:
    if not settlement:
        return ""
    parts: list[str] = []
    reason = settlement.get("error_reason") or settlement.get("errorReason")
    if reason:
        parts.append(str(reason))
    payer = settlement.get("payer")
    if payer:
        parts.append(f"payer={payer}")
    return f" ({', '.join(parts)})" if parts else ""
