from x402 import x402ResourceServer
from x402.extensions.bazaar import bazaar_resource_server_extension
from x402.http import FacilitatorConfig, HTTPFacilitatorClient
from x402.mechanisms.evm.exact.register import register_exact_evm_server
from x402.mechanisms.svm.exact.register import register_exact_svm_server

from x402_biz.config import get_settings

BASE_SEPOLIA = "eip155:84532"
SOLANA_DEVNET = "solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64"

_server: x402ResourceServer | None = None


def _use_local_facilitator() -> bool:
    settings = get_settings()
    if settings.x402_local_facilitator:
        return True
    if settings.app_env != "development":
        return False
    has_relayer = bool(settings.evm_facilitator_private_key or settings.evm_private_key)
    from x402_biz.seller.enable import seller_enabled

    return seller_enabled() and has_relayer


def get_resource_server() -> x402ResourceServer:
    global _server
    if _server is not None:
        return _server

    settings = get_settings()
    if _use_local_facilitator():
        relayer_key = settings.evm_facilitator_private_key or settings.evm_private_key
        if not relayer_key:
            raise RuntimeError(
                "local facilitator requires EVM_FACILITATOR_PRIVATE_KEY or EVM_PRIVATE_KEY"
            )
        from x402_biz.payments.local_facilitator import LocalFacilitatorClient

        facilitator = LocalFacilitatorClient(
            private_key=relayer_key,
            rpc_url=settings.base_sepolia_rpc_url,
        )
    else:
        facilitator = HTTPFacilitatorClient(FacilitatorConfig(url=settings.x402_facilitator_url))

    server = x402ResourceServer(facilitator)

    if settings.x402_seller_evm_pay_to:
        register_exact_evm_server(server, networks=[BASE_SEPOLIA])
    if settings.x402_seller_svm_pay_to:
        register_exact_svm_server(server, networks=[SOLANA_DEVNET])

    server.register_extension(bazaar_resource_server_extension)

    _server = server
    return _server


def reset_resource_server() -> None:
    global _server
    _server = None
