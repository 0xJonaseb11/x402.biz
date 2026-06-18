from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from x402_biz.models.discovery import ServiceCandidate
from x402_biz.orchestrator import nodes
from x402_biz.orchestrator.graph import build_graph
from x402_biz.orchestrator.state import TaskState


@pytest.fixture
def mock_candidates():
    return [
        ServiceCandidate(
            service="Deep Research API",
            provider="Deep Research API",
            url="https://example.com/deep-research",
            price_usdc=Decimal("0.005"),
            network="solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64",
            reputation_score=80.0,
            rank_score=0.9,
        )
    ]


def test_discover_node_returns_candidates(monkeypatch, mock_candidates):
    bazaar = MagicMock()
    bazaar.search.return_value = mock_candidates
    monkeypatch.setattr(nodes, "get_bazaar", lambda: bazaar)

    result = nodes.discover_node(
        {
            "intent": "defi research",
            "budget_usdc": "5",
            "preferred_networks": ["solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64"],
        }
    )

    assert result["status"] == "negotiating"
    assert len(result["candidates"]) == 1
    bazaar.search.assert_called_once()


def test_negotiate_node_selects_provider(mock_candidates):
    state: TaskState = {
        "candidates": [c.to_dict() for c in mock_candidates],
        "budget_usdc": "5",
        "preferred_networks": ["solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64"],
    }
    result = nodes.negotiate_node(state)
    assert result["status"] == "authorizing"
    assert result["selected_provider"]["url"] == "https://example.com/deep-research"
    assert result["quote"]["price_usdc"] == "0.005000"


def test_graph_with_mock_discovery(
    monkeypatch, mock_candidates, mock_buyer, zero_daily_spend, mock_reputation
):
    bazaar = MagicMock()
    bazaar.search.return_value = mock_candidates
    monkeypatch.setattr(nodes, "get_bazaar", lambda: bazaar)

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
