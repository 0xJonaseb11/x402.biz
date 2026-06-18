from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from x402_biz.main import create_app


def test_list_tasks(monkeypatch):
    repo = MagicMock()
    repo.list_recent.return_value = [
        {
            "id": "00000000-0000-0000-0000-000000000001",
            "status": "completed",
            "intent": "research",
            "budget_usdc": "5.000000",
            "preferred_networks": [],
        },
        {
            "id": "00000000-0000-0000-0000-000000000002",
            "status": "failed",
            "intent": "other",
            "budget_usdc": "1.000000",
            "preferred_networks": [],
        },
    ]
    monkeypatch.setattr("x402_biz.gateway.routes.tasks.get_repo", lambda: repo)

    client = TestClient(create_app())
    response = client.get("/v1/tasks")
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 2
    assert body[0]["status"] == "completed"
    repo.list_recent.assert_called_once_with(limit=50, status=None)


def test_list_tasks_filters_status(monkeypatch):
    repo = MagicMock()
    repo.list_recent.return_value = []
    monkeypatch.setattr("x402_biz.gateway.routes.tasks.get_repo", lambda: repo)

    client = TestClient(create_app())
    response = client.get("/v1/tasks?status=awaiting_approval&limit=10")
    assert response.status_code == 200
    repo.list_recent.assert_called_once_with(limit=10, status="awaiting_approval")
