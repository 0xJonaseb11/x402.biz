from decimal import Decimal

from x404.models.monitoring import MonitorAlert
from x404.monitoring.context import TaskMonitorContext
from x404.monitoring.rules import evaluate_alerts


def test_no_alerts_on_clean_completion():
    ctx = TaskMonitorContext(
        task_id="task-1",
        status="completed",
        budget_usdc=Decimal("5"),
        daily_spent_usdc=Decimal("1"),
        payment_receipt={"success": True, "amount_usdc": "0.01"},
        verification_report={"passed": True},
    )
    alerts = evaluate_alerts(
        ctx,
        spend_alert_usdc=Decimal("50"),
        daily_cap_usdc=Decimal("1000"),
    )
    assert alerts == []


def test_payment_failure_alert():
    ctx = TaskMonitorContext(
        task_id="task-1",
        status="failed",
        budget_usdc=Decimal("5"),
        daily_spent_usdc=Decimal("0"),
        payment_receipt={"success": False, "network": "eip155:84532"},
    )
    alerts = evaluate_alerts(ctx, spend_alert_usdc=Decimal("50"), daily_cap_usdc=Decimal("1000"))
    codes = {a.code for a in alerts}
    assert "payment_failure" in codes
    assert alerts[0].severity == "critical"


def test_verification_failure_alert():
    ctx = TaskMonitorContext(
        task_id="task-1",
        status="failed",
        budget_usdc=Decimal("5"),
        daily_spent_usdc=Decimal("0"),
        verification_report={"passed": False, "checks": []},
    )
    alerts = evaluate_alerts(ctx, spend_alert_usdc=Decimal("50"), daily_cap_usdc=Decimal("1000"))
    assert any(a.code == "verification_failure" for a in alerts)


def test_spend_spike_alert():
    ctx = TaskMonitorContext(
        task_id="task-1",
        status="completed",
        budget_usdc=Decimal("100"),
        daily_spent_usdc=Decimal("60"),
        payment_receipt={"success": True, "amount_usdc": "75.00"},
        verification_report={"passed": True},
    )
    alerts = evaluate_alerts(ctx, spend_alert_usdc=Decimal("50"), daily_cap_usdc=Decimal("1000"))
    assert any(a.code == "spend_spike" for a in alerts)


def test_monitoring_agent_analyze():
    class FakePayments:
        def sum_settled_last_24h(self):
            return Decimal("900")

    from x404.monitoring.agent import MonitoringAgent

    report = MonitoringAgent(FakePayments()).analyze_task(
        {
            "task_id": "task-99",
            "status": "failed",
            "budget_usdc": "200",
            "verification_report": {"passed": False},
            "error": "verification failed",
        }
    )
    assert report.task_id == "task-99"
    assert report.has_alerts
    assert any(a.code == "verification_failure" for a in report.alerts)
    assert any(a.code == "daily_spend_pressure" for a in report.alerts)
