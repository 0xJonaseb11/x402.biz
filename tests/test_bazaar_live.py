import pytest

from x402_biz.config import get_settings
from x402_biz.discovery.bazaar import BazaarClient

pytestmark = pytest.mark.integration


@pytest.mark.skipif(
    not get_settings().supabase_url,
    reason="network test only",
)
def test_bazaar_live_search():
    client = BazaarClient()
    results = client.search(
        "research",
        ["eip155:84532", "solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64"],
        "10",
    )
    assert len(results) > 0
    assert results[0].url
    assert results[0].price_usdc >= 0
