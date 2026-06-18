from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from x402_biz.main import create_app


def test_list_monitor_alerts(monkeypatch):
    repo = MagicMock()
    repo.list_recent_alerts.return_value = [
        {
            "task_id": "00000000-0000-0000-0000-000000000001",
            "event_type": "monitor.alert",
            "payload": {
                "code": "verification_failure",
                "severity": "critical",
                "message": "independent verification failed",
                "detail": {},
                "task_id": "00000000-0000-0000-0000-000000000001",
            },
        }
    ]
    monkeypatch.setattr(
        "x402_biz.gateway.routes.monitoring.get_monitoring_repo",
        lambda: repo,
    )

    client = TestClient(create_app())
    response = client.get("/v1/monitoring/alerts")
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["code"] == "verification_failure"
    assert body[0]["severity"] == "critical"
