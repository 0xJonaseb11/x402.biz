from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from x402_biz.gateway import auth
from x402_biz.gateway.routes import tasks as tasks_routes
from x402_biz.main import create_app


@pytest.fixture(autouse=True)
def auth_disabled(monkeypatch):
    monkeypatch.setattr(auth, "load_api_keys", lambda: {})


@pytest.fixture
def task_row():
    return {
        "id": str(uuid4()),
        "status": "discovering",
        "intent": "research",
        "budget_usdc": "5",
        "preferred_networks": [],
    }


def test_create_without_key_skips_idempotency(monkeypatch, task_row):
    repo = MagicMock()
    repo.create.return_value = task_row
    idem = MagicMock()
    monkeypatch.setattr(tasks_routes, "get_repo", lambda: repo)
    monkeypatch.setattr(tasks_routes, "get_runner", lambda: MagicMock())
    monkeypatch.setattr(tasks_routes, "get_idempotency_repo", lambda: idem)

    client = TestClient(create_app())
    resp = client.post("/v1/tasks", json={"intent": "research", "budget_usdc": "5"})
    assert resp.status_code == 201
    idem.get_task_id.assert_not_called()
    idem.save.assert_not_called()


def test_first_request_saves_key(monkeypatch, task_row):
    repo = MagicMock()
    repo.create.return_value = task_row
    idem = MagicMock()
    idem.get_task_id.return_value = None
    monkeypatch.setattr(tasks_routes, "get_repo", lambda: repo)
    monkeypatch.setattr(tasks_routes, "get_runner", lambda: MagicMock())
    monkeypatch.setattr(tasks_routes, "get_idempotency_repo", lambda: idem)

    client = TestClient(create_app())
    resp = client.post(
        "/v1/tasks",
        json={"intent": "research", "budget_usdc": "5"},
        headers={"Idempotency-Key": "abc-123"},
    )
    assert resp.status_code == 201
    repo.create.assert_called_once()
    idem.save.assert_called_once_with("abc-123", task_row["id"])


def test_repeat_request_returns_existing_task(monkeypatch, task_row):
    repo = MagicMock()
    repo.get.return_value = task_row
    idem = MagicMock()
    idem.get_task_id.return_value = task_row["id"]
    monkeypatch.setattr(tasks_routes, "get_repo", lambda: repo)
    monkeypatch.setattr(tasks_routes, "get_runner", lambda: MagicMock())
    monkeypatch.setattr(tasks_routes, "get_idempotency_repo", lambda: idem)

    client = TestClient(create_app())
    resp = client.post(
        "/v1/tasks",
        json={"intent": "research", "budget_usdc": "5"},
        headers={"Idempotency-Key": "abc-123"},
    )
    assert resp.status_code == 201
    assert resp.json()["id"] == task_row["id"]
    repo.create.assert_not_called()
    idem.save.assert_not_called()
