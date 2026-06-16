from decimal import Decimal
from unittest.mock import MagicMock
from uuid import UUID

from x404.models.monitoring import MonitorAlert, MonitoringReport
from x404.orchestrator.runner import TaskRunner


def test_runner_emits_monitor_alerts(monkeypatch):
    task_id = UUID("00000000-0000-0000-0000-000000000010")
    repo = MagicMock()
    repo.get.return_value = {
        "id": str(task_id),
        "status": "discovering",
        "intent": "test",
        "budget_usdc": "5",
        "preferred_networks": [],
    }

    agent = MagicMock()
    agent.analyze_task.return_value = MonitoringReport(
        task_id=str(task_id),
        alerts=[
            MonitorAlert(
                code="task_failure",
                severity="warning",
                message="task ended in failed state",
                detail={"error": "boom"},
            )
        ],
    )
    monkeypatch.setattr("x404.monitoring.agent.get_monitoring_agent", lambda: agent)
    monkeypatch.setattr(
        "x404.orchestrator.graph.orchestrator.invoke",
        lambda state: {"status": "failed", "error": "boom", "task_id": str(task_id)},
    )

    TaskRunner(repo=repo, payments=MagicMock()).run(task_id)

    alert_calls = [
        c for c in repo.append_event.call_args_list if c.args[1] == "monitor.alert"
    ]
    assert len(alert_calls) == 1
    assert alert_calls[0].args[2]["code"] == "task_failure"
