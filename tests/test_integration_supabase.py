import pytest
from decimal import Decimal
from uuid import UUID
from fastapi.testclient import TestClient

from x404.config import get_settings
from x404.db.repositories.tasks import TaskRepository
from x404.main import app
from x404.orchestrator.runner import TaskRunner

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
def test_runner_persists_completed():
    repo = TaskRepository()
    row = repo.create("integration runner test", Decimal("3"), [])
    task_id = UUID(row["id"])

    TaskRunner(repo).run(task_id)

    fetched = repo.get(task_id)
    assert fetched is not None
    assert fetched["status"] == "completed"
    assert fetched["verification_report"] is not None

    events = repo.list_events(task_id)
    types = {e["event_type"] for e in events}
    assert "task.orchestrator_started" in types
    assert "task.completed" in types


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
def test_api_create_task_persists_and_completes():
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
    assert detail.json()["status"] == "completed"

    events = client.get(f"/v1/tasks/{task_id}/events")
    assert events.status_code == 200
    types = {e["event_type"] for e in events.json()}
    assert "task.created" in types
    assert "task.completed" in types
