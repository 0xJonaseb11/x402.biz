"""CAIP-2 network identifiers and testnet defaults."""

BASE_SEPOLIA = "eip155:84532"
SOLANA_DEVNET = "solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64"

DEFAULT_TESTNET_NETWORKS = [BASE_SEPOLIA, SOLANA_DEVNET]

NETWORK_ALIASES: dict[str, str] = {
    "base-sepolia": BASE_SEPOLIA,
    "base_sepolia": BASE_SEPOLIA,
    "84532": BASE_SEPOLIA,
    "solana-devnet": SOLANA_DEVNET,
    "solana_devnet": SOLANA_DEVNET,
}


def resolve_network(value: str) -> str:
    key = value.strip().lower()
    if key in NETWORK_ALIASES:
        return NETWORK_ALIASES[key]
    return value.strip()


def resolve_networks(values: list[str]) -> list[str]:
    return [resolve_network(v) for v in values]
