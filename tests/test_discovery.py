from decimal import Decimal

from x404.discovery.parser import parse_amount_usdc, parse_resource, pick_accept
from x404.discovery.ranking import rank_candidates, select_top

BAZAAR_FIXTURE = {
    "resources": [
        {
            "serviceName": "Deep Research API",
            "description": "Research on DeFi topics",
            "resource": "https://example.com/deep-research",
            "quality": {"l30DaysTotalCalls": 3, "l30DaysUniquePayers": 2},
            "accepts": [
                {
                    "amount": "5000",
                    "asset": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
                    "network": "eip155:8453",
                    "scheme": "exact",
                    "payTo": "0xabc",
                },
                {
                    "amount": "5000",
                    "asset": "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",
                    "network": "solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64",
                    "scheme": "exact",
                    "payTo": "SolPubkey",
                },
            ],
            "extensions": {
                "bazaar": {
                    "schema": {
                        "properties": {
                            "input": {"type": "object"},
                            "output": {"type": "object"},
                        }
                    }
                }
            },
        },
        {
            "serviceName": "Expensive API",
            "description": "Too costly",
            "resource": "https://example.com/expensive",
            "accepts": [
                {
                    "amount": "500000000",
                    "network": "eip155:84532",
                    "scheme": "exact",
                }
            ],
        },
    ]
}


def test_parse_amount_usdc():
    assert parse_amount_usdc("5000") == Decimal("0.005000")


def test_parse_resource_prefers_solana_devnet():
    item = BAZAAR_FIXTURE["resources"][0]
    preferred = ["solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64"]
    candidate = parse_resource(item, preferred)
    assert candidate is not None
    assert candidate.network == preferred[0]
    assert candidate.price_usdc == Decimal("0.005000")


def test_rank_candidates_prefers_affordable():
    preferred = ["solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64"]
    candidates = [
        c
        for item in BAZAAR_FIXTURE["resources"]
        if (c := parse_resource(item, preferred)) is not None
    ]
    ranked = rank_candidates(candidates, Decimal("1.0"), preferred)
    assert ranked[0].service == "Deep Research API"


def test_select_top_within_budget():
    preferred = ["solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64"]
    candidates = [
        c
        for item in BAZAAR_FIXTURE["resources"]
        if (c := parse_resource(item, preferred)) is not None
    ]
    top = select_top(candidates, Decimal("0.01"), preferred)
    assert top is not None
    assert top.url == "https://example.com/deep-research"


def test_pick_accept_lowest_price():
    accepts = [
        {"amount": "9000", "network": "eip155:84532", "scheme": "exact"},
        {"amount": "1000", "network": "eip155:84532", "scheme": "exact"},
    ]
    picked = pick_accept(accepts, ["eip155:84532"])
    assert picked["amount"] == "1000"
