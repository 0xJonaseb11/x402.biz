from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from x404.orchestrator import nodes


@pytest.fixture
def zero_daily_spend(monkeypatch):
    monkeypatch.setattr(
        "x404.db.repositories.payments.PaymentRepository.sum_settled_last_24h",
        lambda self: Decimal("0"),
    )


def test_authorize_auto(zero_daily_spend):
    state = {
        "budget_usdc": "10",
        "quote": {"price_usdc": "5.000000"},
    }
    result = nodes.authorize_node(state)
    assert result["status"] == "procuring"
    assert result["spend_level"] == 1


def test_authorize_level3_hold(zero_daily_spend):
    state = {
        "budget_usdc": "200",
        "quote": {"price_usdc": "150.000000"},
    }
    result = nodes.authorize_node(state)
    assert result["status"] == "awaiting_approval"
    assert result["spend_level"] == 3


def test_authorize_passes_when_preapproved(zero_daily_spend):
    state = {
        "budget_usdc": "200",
        "quote": {"price_usdc": "150.000000"},
        "spend_approved": True,
    }
    result = nodes.authorize_node(state)
    assert result["status"] == "procuring"
