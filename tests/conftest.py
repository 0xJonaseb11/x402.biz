import pytest
from unittest.mock import MagicMock

from x404.payments.models import PaidResourceResult


@pytest.fixture
def mock_buyer(monkeypatch):
    buyer = MagicMock()
    buyer.pay_for_resource.return_value = PaidResourceResult(
        url="https://example.com/deep-research",
        status_code=200,
        network="solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64",
        scheme="exact",
        body='{"ok":true}',
        success=True,
        tx_signature="tx123",
        settlement={
            "success": True,
            "transaction": "tx123",
            "network": "solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64",
        },
    )
    monkeypatch.setattr("x404.orchestrator.nodes.get_buyer", lambda: buyer)
    return buyer
