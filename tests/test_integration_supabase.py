from decimal import Decimal
from unittest.mock import MagicMock
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from x402_biz.config import get_settings
from x402_biz.db.repositories.contracts import ContractRepository
from x402_biz.db.repositories.payments import PaymentRepository
from x402_biz.db.repositories.tasks import TaskRepository
from x402_biz.e2e.lifecycle import assert_success_lifecycle
from x402_biz.main import app
from x402_biz.models.discovery import ServiceCandidate
from x402_biz.orchestrator.runner import TaskRunner

pytestmark = pytest.mark.integration

requires_supabase = pytest.mark.skipif(
    not get_settings().supabase_url or not get_settings().supabase_service_role_key,
    reason="SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY required",
)


@requires_supabase
def test_repository_create_and_read():
    repo = TaskRepository()
    row = repo.create("integration repo test", Decimal("1.5"), ["eip155:84532"])
    task_id = UUID(row["id"])

    fetched = repo.get(task_id)
    assert fetched is not None
    assert fetched["intent"] == "integration repo test"
    assert fetched["status"] == "discovering"

    events = repo.list_events(task_id)
    assert any(e["event_type"] == "task.created" for e in events)


@requires_supabase
def test_runner_persists_completed(
    monkeypatch, mock_buyer, zero_daily_spend, mock_monitoring, mock_reputation
):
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
    monkeypatch.setattr("x402_biz.orchestrator.nodes.get_bazaar", lambda: bazaar)

    repo = TaskRepository()
    row = repo.create("integration runner test", Decimal("3"), [])
    task_id = UUID(row["id"])

    TaskRunner(repo).run(task_id)

    fetched = repo.get(task_id)
    assert fetched is not None
    assert fetched["status"] == "completed"
    assert fetched["selected_provider"] is not None
    assert fetched["payment_receipt"] is not None

    payment = PaymentRepository().get_by_task(task_id)
    assert payment is not None
    assert payment["tx_signature"] == "tx123"

    contract = ContractRepository().get_by_task(task_id)
    assert contract is not None
    assert contract["provider_url"] == candidate.url
    assert str(contract["price_usdc"]) == f"{candidate.price_usdc:.6f}"

    events = repo.list_events(task_id)
    types = {e["event_type"] for e in events}
    assert "task.contract_signed" in types
    assert_success_lifecycle(types)


@requires_supabase
def test_runner_safe_marks_failed_on_error(monkeypatch):
    repo = TaskRepository()
    row = repo.create("integration failure test", Decimal("1"), [])
    task_id = UUID(row["id"])

    def boom(_self, _task_id):
        raise RuntimeError("simulated orchestrator error")

    monkeypatch.setattr(TaskRunner, "run", boom)
    TaskRunner(repo).run_safe(task_id)

    fetched = repo.get(task_id)
    assert fetched is not None
    assert fetched["status"] == "failed"
    assert "simulated orchestrator error" in (fetched["error"] or "")


@requires_supabase
def test_api_create_task_persists_and_completes(
    monkeypatch, mock_buyer, zero_daily_spend, mock_monitoring, mock_reputation
):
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
    monkeypatch.setattr("x402_biz.orchestrator.nodes.get_bazaar", lambda: bazaar)

    client = TestClient(app)
    response = client.post(
        "/v1/tasks",
        json={"intent": "integration api test", "budget_usdc": "4.25"},
    )
    assert response.status_code == 201
    body = response.json()
    task_id = body["id"]
    assert body["status"] == "discovering"

    detail = client.get(f"/v1/tasks/{task_id}")
    assert detail.status_code == 200
    detail_body = detail.json()
    assert detail_body["status"] == "completed"
    assert detail_body["selected_provider"] is not None

    events = client.get(f"/v1/tasks/{task_id}/events")
    assert events.status_code == 200
    types = {e["event_type"] for e in events.json()}
    assert "task.created" in types
    assert_success_lifecycle(types)
