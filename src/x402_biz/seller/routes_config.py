from x402.http.types import PaymentOption, RouteConfig, RoutesConfig

from x402_biz.config import get_settings
from x402_biz.seller.catalog import build_research_bazaar_extension
from x402_biz.seller.server import BASE_SEPOLIA, SOLANA_DEVNET

# Base Sepolia USDC EIP-712 domain + facilitator gas hint (x402 testnet quirk).
BASE_SEPOLIA_EVM_EXTRA = {
    "name": "USDC",
    "version": "2",
    "gasLimit": "10000000000000",
}


def build_seller_routes() -> RoutesConfig:
    settings = get_settings()
    accepts: list[PaymentOption] = []

    if settings.x402_seller_evm_pay_to:
        accepts.append(
            PaymentOption(
                scheme="exact",
                pay_to=settings.x402_seller_evm_pay_to,
                price=settings.x402_seller_research_price,
                network=BASE_SEPOLIA,
                extra=BASE_SEPOLIA_EVM_EXTRA,
            )
        )
    if settings.x402_seller_svm_pay_to:
        accepts.append(
            PaymentOption(
                scheme="exact",
                pay_to=settings.x402_seller_svm_pay_to,
                price=settings.x402_seller_research_price,
                network=SOLANA_DEVNET,
            )
        )

    resource_url = f"{settings.x402_public_base_url.rstrip('/')}/v1/seller/research"
    bazaar = build_research_bazaar_extension()

    return {
        "GET /v1/seller/research": RouteConfig(
            accepts=accepts,
            resource=resource_url,
            description="Paid agent research summary via x402",
            mime_type="application/json",
            service_name="X404 Research",
            tags=["research", "agent"],
            extensions=bazaar,
        ),
    }
