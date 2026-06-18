from typing import Any

from x402_biz.config import get_settings
from x402_biz.seller.enable import seller_enabled
from x402_biz.seller.schemas import RESEARCH_OUTPUT_SCHEMA
from x402_biz.seller.server import BASE_SEPOLIA, SOLANA_DEVNET


def build_x402_manifest() -> dict[str, Any]:
    settings = get_settings()
    resources: list[dict[str, Any]] = []

    if not seller_enabled():
        return {"version": 2, "resources": resources}

    base = settings.x402_public_base_url.rstrip("/")
    research_url = f"{base}/v1/seller/research"

    if settings.x402_seller_evm_pay_to:
        resources.append(
            _research_resource(
                url=research_url,
                network=BASE_SEPOLIA,
                pay_to=settings.x402_seller_evm_pay_to,
                price=settings.x402_seller_research_price,
            )
        )
    if settings.x402_seller_svm_pay_to:
        resources.append(
            _research_resource(
                url=research_url,
                network=SOLANA_DEVNET,
                pay_to=settings.x402_seller_svm_pay_to,
                price=settings.x402_seller_research_price,
            )
        )

    return {"version": 2, "resources": resources}


def build_agent_card() -> dict[str, Any]:
    settings = get_settings()
    networks: list[str] = []
    if settings.x402_seller_evm_pay_to:
        networks.append(BASE_SEPOLIA)
    if settings.x402_seller_svm_pay_to:
        networks.append(SOLANA_DEVNET)

    base = settings.x402_public_base_url.rstrip("/") if settings.x402_public_base_url else ""

    return {
        "name": "X404 Research Agent",
        "description": "Paid research summaries via x402 on Base Sepolia and Solana Devnet",
        "url": base or None,
        "capabilities": ["research"],
        "payment": {
            "protocol": "x402",
            "networks": networks,
        },
    }


def _research_resource(
    *,
    url: str,
    network: str,
    pay_to: str,
    price: str,
) -> dict[str, Any]:
    return {
        "url": url,
        "method": "GET",
        "description": "Paid agent research summary",
        "mimeType": "application/json",
        "scheme": "exact",
        "network": network,
        "payTo": pay_to,
        "price": price,
        "outputSchema": RESEARCH_OUTPUT_SCHEMA,
    }
