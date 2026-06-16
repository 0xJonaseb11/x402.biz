from decimal import Decimal
from unittest.mock import MagicMock
from uuid import UUID

import pytest

from x404.models.discovery import ServiceCandidate
from x404.orchestrator.graph import build_graph
from x404.orchestrator.runner import TaskRunner
from x404.orchestrator.state import TaskState


@pytest.fixture
def expensive_candidate():
    return ServiceCandidate(
        service="Premium API",
        provider="Premium API",
        url="https://example.com/premium",
        price_usdc=Decimal("150"),
        network="solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64",
        reputation_score=90.0,
        rank_score=0.95,
    )


def test_graph_holds_level3_spend(monkeypatch, expensive_candidate):
    bazaar = MagicMock()
    bazaar.search.return_value = [expensive_candidate]
    monkeypatch.setattr(nodes := __import__("x404.orchestrator.nodes", fromlist=["nodes"]), "get_bazaar", lambda: bazaar)
    monkeypatch.setattr(
        "x404.db.repositories.payments.PaymentRepository.sum_settled_last_24h",
        lambda self: Decimal("0"),
    )

    graph = build_graph()
    result = graph.invoke(
        {
            "task_id": "00000000-0000-0000-0000-000000000002",
            "status": "discovering",
            "intent": "premium research",
            "budget_usdc": "200",
            "preferred_networks": ["solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64"],
        }
    )
    assert result["status"] == "awaiting_approval"
    assert result.get("payment_receipt") is None


def test_resume_after_approval(
    monkeypatch, mock_buyer, mock_monitoring, mock_reputation, expensive_candidate
):
    monkeypatch.setattr(
        "x404.db.repositories.payments.PaymentRepository.sum_settled_last_24h",
        lambda self: Decimal("0"),
    )
    repo = MagicMock()
    task_id = UUID("00000000-0000-0000-0000-000000000003")
    quote = {
        "provider": "Premium API",
        "url": "https://example.com/premium",
        "price_usdc": "150.000000",
        "network": "solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64",
        "scheme": "exact",
    }
    repo.get.return_value = {
        "id": str(task_id),
        "status": "awaiting_approval",
        "intent": "premium",
        "budget_usdc": "200",
        "preferred_networks": [],
        "selected_provider": expensive_candidate.to_dict(),
        "quote": quote,
    }
    payments = MagicMock()
    payments.create.return_value = {"id": "pay-1"}
    payments.sum_settled_last_24h.return_value = Decimal("0")

    runner = TaskRunner(repo=repo, payments=payments)
    result = runner.resume_approved(task_id)
    assert result["status"] == "completed"
    mock_buyer.pay_for_resource.assert_called_once()
