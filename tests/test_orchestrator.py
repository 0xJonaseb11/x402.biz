from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from x404.models.discovery import ServiceCandidate
from x404.orchestrator import nodes
from x404.orchestrator.graph import build_graph
from x404.orchestrator.state import TaskState
from x404.util.money import normalize_budget


@pytest.fixture
def mock_bazaar(monkeypatch):
    candidate = ServiceCandidate(
        service="Deep Research API",
        provider="Deep Research API",
        url="https://example.com/deep-research",
        price_usdc=Decimal("0.005"),
        network="solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64",
        reputation_score=80.0,
        rank_score=0.9,
    )
    bazaar = MagicMock()
    bazaar.search.return_value = [candidate]
    monkeypatch.setattr(nodes, "get_bazaar", lambda: bazaar)
    return bazaar


def test_graph_reaches_completed(mock_bazaar, mock_buyer, zero_daily_spend):
    graph = build_graph()
    initial: TaskState = {
        "task_id": "00000000-0000-0000-0000-000000000001",
        "status": "discovering",
        "intent": "research",
        "budget_usdc": "5",
        "preferred_networks": ["solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64"],
    }
    result = graph.invoke(initial)
    assert result["status"] == "completed"
    assert result["selected_provider"] is not None
    assert result["payment_receipt"] is not None
    mock_buyer.pay_for_resource.assert_called_once()


def test_verify_node_sets_report():
    result = nodes.verify_node({})
    assert result["verification_report"]["passed"] is True


def test_normalize_budget():
    assert normalize_budget(Decimal("1.5")) == Decimal("1.500000")
