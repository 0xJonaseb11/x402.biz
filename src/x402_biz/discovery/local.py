from decimal import Decimal

from x402_biz.config import get_settings
from x402_biz.models.discovery import ServiceCandidate
from x402_biz.seller.enable import seller_enabled
from x402_biz.seller.schemas import RESEARCH_OUTPUT_SCHEMA
from x402_biz.seller.server import BASE_SEPOLIA, SOLANA_DEVNET


def parse_seller_price(value: str) -> Decimal:
    return Decimal(value.strip().removeprefix("$")).quantize(Decimal("0.000001"))


def local_seller_candidates(preferred_networks: list[str]) -> list[ServiceCandidate]:
    if not seller_enabled():
        return []

    settings = get_settings()
    base = settings.x402_public_base_url.rstrip("/")
    url = f"{base}/v1/seller/research"
    price = parse_seller_price(settings.x402_seller_research_price)
    preferred = set(preferred_networks)

    candidates: list[ServiceCandidate] = []
    for network, pay_to in (
        (BASE_SEPOLIA, settings.x402_seller_evm_pay_to),
        (SOLANA_DEVNET, settings.x402_seller_svm_pay_to),
    ):
        if not pay_to or network not in preferred:
            continue
        candidates.append(
            ServiceCandidate(
                service="X404 Research Agent",
                provider="X404 Research Agent",
                url=url,
                price_usdc=price,
                network=network,
                scheme="exact",
                reputation_score=95.0,
                description="Paid research summaries via local x402 seller",
                output_schema=RESEARCH_OUTPUT_SCHEMA,
            )
        )
    return candidates
