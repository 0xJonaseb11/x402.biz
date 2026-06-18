"""In-process x402 facilitator for local Base Sepolia development."""

from __future__ import annotations

from x402 import x402Facilitator
from x402.mechanisms.evm.exact.register import register_exact_evm_facilitator
from x402.mechanisms.evm.signers import FacilitatorWeb3Signer
from x402.schemas import (
    PaymentPayload,
    PaymentPayloadV1,
    PaymentRequirements,
    PaymentRequirementsV1,
    SettleResponse,
    SupportedResponse,
    VerifyResponse,
)

from x402_biz.networks import BASE_SEPOLIA

DEFAULT_BASE_SEPOLIA_RPC = "https://base-sepolia-rpc.publicnode.com"


class LocalFacilitatorClient:
    """FacilitatorClient adapter backed by x402Facilitator + web3 relayer."""

    def __init__(self, private_key: str, rpc_url: str = DEFAULT_BASE_SEPOLIA_RPC) -> None:
        self._facilitator = x402Facilitator()
        signer = FacilitatorWeb3Signer(private_key=private_key, rpc_url=rpc_url)
        register_exact_evm_facilitator(self._facilitator, signer, networks=[BASE_SEPOLIA])

    async def verify(
        self,
        payload: PaymentPayload | PaymentPayloadV1,
        requirements: PaymentRequirements | PaymentRequirementsV1,
    ) -> VerifyResponse:
        return await self._facilitator.verify(payload, requirements)

    async def settle(
        self,
        payload: PaymentPayload | PaymentPayloadV1,
        requirements: PaymentRequirements | PaymentRequirementsV1,
    ) -> SettleResponse:
        return await self._facilitator.settle(payload, requirements)

    def get_supported(self) -> SupportedResponse:
        return self._facilitator.get_supported()
