from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from x402_biz.main import create_app


def test_list_approval_inbox(monkeypatch):
    repo = MagicMock()
    repo.list_by_status.return_value = [
        {
            "id": "00000000-0000-0000-0000-000000000003",
            "status": "awaiting_approval",
            "intent": "premium research",
            "budget_usdc": "200.000000",
            "preferred_networks": [],
            "selected_provider": {"url": "https://example.com/premium"},
            "quote": {"price_usdc": "150.000000"},
        }
    ]
    monkeypatch.setattr(
        "x402_biz.gateway.routes.tasks.get_repo",
        lambda: repo,
    )

    client = TestClient(create_app())
    response = client.get("/v1/tasks/approvals")
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["status"] == "awaiting_approval"
    assert body[0]["intent"] == "premium research"
    repo.list_by_status.assert_called_once_with("awaiting_approval", limit=50)


def test_list_approval_inbox_respects_limit(monkeypatch):
    repo = MagicMock()
    repo.list_by_status.return_value = []
    monkeypatch.setattr("x402_biz.gateway.routes.tasks.get_repo", lambda: repo)

    client = TestClient(create_app())
    response = client.get("/v1/tasks/approvals?limit=10")
    assert response.status_code == 200
    repo.list_by_status.assert_called_once_with("awaiting_approval", limit=10)
