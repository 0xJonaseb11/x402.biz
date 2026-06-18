from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from x402_biz.models.discovery import ServiceCandidate
from x402_biz.orchestrator import nodes
from x402_biz.orchestrator.graph import build_graph
from x402_biz.orchestrator.state import TaskState
from x402_biz.util.money import normalize_budget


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


def test_graph_reaches_completed(mock_bazaar, mock_buyer, zero_daily_spend, mock_reputation):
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
    assert result["execution_manifest"] is not None
    assert result["verification_report"]["passed"] is True
    assert result["output_artifact_uri"].startswith("artifact://tasks/")
    assert result["reputation_report"]["score"] == 100.0
    mock_buyer.pay_for_resource.assert_called_once()
    mock_reputation.record_outcome.assert_called_once()


def test_reputation_node_records_success(mock_reputation):
    state: TaskState = {
        "selected_provider": {"url": "https://example.com/api", "network": "eip155:84532"},
        "quote": {
            "url": "https://example.com/api",
            "price_usdc": "0.01",
            "network": "eip155:84532",
        },
        "verification_report": {"passed": True},
    }
    result = nodes.reputation_node(state)
    assert result["status"] == "completed"
    assert result["reputation_report"]["score"] == 100.0


def test_verify_node_fails_without_manifest():
    result = nodes.verify_node({})
    assert result["status"] == "failed"
    assert "manifest" in result["error"]


def test_execute_node_builds_manifest():
    state: TaskState = {
        "task_id": "task-1",
        "intent": "research",
        "task_output": '{"ok":true}',
        "quote": {
            "url": "https://example.com/api",
            "network": "eip155:84532",
            "price_usdc": "0.01",
        },
        "selected_provider": {"url": "https://example.com/api"},
    }
    result = nodes.execute_node(state)
    assert result["status"] == "verifying"
    assert result["execution_manifest"]["content_hash"]


def test_normalize_budget():
    assert normalize_budget(Decimal("1.5")) == Decimal("1.500000")
