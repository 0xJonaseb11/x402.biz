from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from x402_biz.gateway import auth
from x402_biz.gateway.auth import Role
from x402_biz.gateway.routes import tasks as tasks_routes
from x402_biz.main import create_app


@pytest.fixture
def api_keys(monkeypatch):
    keys = {
        "admin-key": Role.ADMIN,
        "human-key": Role.HUMAN,
        "agent-key": Role.AGENT,
    }
    monkeypatch.setattr(auth, "load_api_keys", lambda: keys)
    return keys


@pytest.fixture
def task_row():
    return {
        "id": str(uuid4()),
        "status": "discovering",
        "intent": "research",
        "budget_usdc": "5",
        "preferred_networks": [],
    }


def test_auth_disabled_allows_open_access(monkeypatch, task_row):
    monkeypatch.setattr(auth, "load_api_keys", lambda: {})
    repo = MagicMock()
    repo.list_recent.return_value = [task_row]
    monkeypatch.setattr(tasks_routes, "get_repo", lambda: repo)

    client = TestClient(create_app())
    resp = client.get("/v1/tasks")
    assert resp.status_code == 200


def test_missing_key_rejected_when_enabled(api_keys):
    client = TestClient(create_app())
    resp = client.get("/v1/tasks")
    assert resp.status_code == 401


def test_agent_can_create_task(api_keys, monkeypatch, task_row):
    repo = MagicMock()
    repo.create.return_value = task_row
    monkeypatch.setattr(tasks_routes, "get_repo", lambda: repo)
    monkeypatch.setattr(tasks_routes, "get_runner", lambda: MagicMock())

    client = TestClient(create_app())
    resp = client.post(
        "/v1/tasks",
        json={"intent": "research", "budget_usdc": "5"},
        headers={"X-API-Key": "agent-key"},
    )
    assert resp.status_code == 201


def test_agent_cannot_approve(api_keys, monkeypatch, task_row):
    repo = MagicMock()
    repo.get.return_value = {**task_row, "status": "awaiting_approval"}
    monkeypatch.setattr(tasks_routes, "get_repo", lambda: repo)
    monkeypatch.setattr(tasks_routes, "get_runner", lambda: MagicMock())

    client = TestClient(create_app())
    resp = client.post(
        f"/v1/tasks/{task_row['id']}/approve",
        headers={"X-API-Key": "agent-key"},
    )
    assert resp.status_code == 403


def test_human_can_approve(api_keys, monkeypatch, task_row):
    repo = MagicMock()
    repo.get.return_value = {**task_row, "status": "awaiting_approval"}
    monkeypatch.setattr(tasks_routes, "get_repo", lambda: repo)
    monkeypatch.setattr(tasks_routes, "get_runner", lambda: MagicMock())

    client = TestClient(create_app())
    resp = client.post(
        f"/v1/tasks/{task_row['id']}/approve",
        headers={"X-API-Key": "human-key"},
    )
    assert resp.status_code == 200


def test_admin_can_approve(api_keys, monkeypatch, task_row):
    repo = MagicMock()
    repo.get.return_value = {**task_row, "status": "awaiting_approval"}
    monkeypatch.setattr(tasks_routes, "get_repo", lambda: repo)
    monkeypatch.setattr(tasks_routes, "get_runner", lambda: MagicMock())

    client = TestClient(create_app())
    resp = client.post(
        f"/v1/tasks/{task_row['id']}/approve",
        headers={"X-API-Key": "admin-key"},
    )
    assert resp.status_code == 200


def test_health_is_public(api_keys):
    client = TestClient(create_app())
    assert client.get("/health").status_code == 200
