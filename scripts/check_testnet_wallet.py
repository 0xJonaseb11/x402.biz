"""Print Base Sepolia buyer wallet readiness for x402 E2E."""

from __future__ import annotations

import sys

import httpx
from eth_account import Account

from x402_biz.config import get_settings
from x402_biz.networks import BASE_SEPOLIA

# Official Circle USDC on Base Sepolia (EIP-3009 / x402 exact scheme).
BASE_SEPOLIA_USDC = "0x036CbD53842c5426634e7929541eC2318f3dCF7e"
RPC_URL = "https://base-sepolia-rpc.publicnode.com"


def erc20_balance(token: str, wallet: str) -> float | None:
    data = "0x70a08231" + wallet[2:].lower().zfill(64)
    response = httpx.post(
        RPC_URL,
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "eth_call",
            "params": [{"to": token, "data": data}, "latest"],
        },
        timeout=20,
    )
    payload = response.json()
    raw = payload.get("result")
    if not raw or raw in ("0x", "0x0"):
        return 0.0
    try:
        return int(raw, 16) / 1_000_000
    except ValueError:
        return None


def eth_balance(wallet: str) -> float | None:
    response = httpx.post(
        RPC_URL,
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "eth_getBalance",
            "params": [wallet, "latest"],
        },
        timeout=20,
    )
    raw = response.json().get("result")
    if not raw:
        return None
    return int(raw, 16) / 1e18


def main() -> int:
    settings = get_settings()
    if not settings.evm_private_key:
        print("error: EVM_PRIVATE_KEY not set", file=sys.stderr)
        return 2

    wallet = Account.from_key(settings.evm_private_key).address
    usdc = erc20_balance(BASE_SEPOLIA_USDC, wallet)
    eth = eth_balance(wallet)

    print(f"network: {BASE_SEPOLIA}")
    print(f"buyer:   {wallet}")
    print(f"usdc:    {usdc if usdc is not None else 'unknown'} (token {BASE_SEPOLIA_USDC})")
    print(f"eth:     {eth if eth is not None else 'unknown'}")
    if settings.x402_seller_evm_pay_to:
        print(f"seller:  {settings.x402_seller_evm_pay_to}")

    if usdc is not None and usdc < 0.01:
        print(
            "\nwarning: need >= 0.01 USDC on Base Sepolia for local seller E2E",
            file=sys.stderr,
        )
        return 1

    print("\nwallet looks funded for a $0.01 x402 payment")
    return 0


if __name__ == "__main__":
    sys.exit(main())
