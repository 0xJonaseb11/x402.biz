from decimal import Decimal
from typing import Any

from x402_biz.config import get_settings
from x402_biz.db.repositories.payments import PaymentRepository
from x402_biz.models.monitoring import MonitoringReport
from x402_biz.monitoring.context import TaskMonitorContext
from x402_biz.monitoring.rules import evaluate_alerts


class MonitoringAgent:
    def __init__(self, payments: PaymentRepository | None = None) -> None:
        self._payments = payments or PaymentRepository()

    def analyze_task(self, result: dict[str, Any]) -> MonitoringReport:
        settings = get_settings()
        task_id = str(result.get("task_id") or "")
        budget = Decimal(str(result.get("budget_usdc") or "0"))
        daily_spent = self._payments.sum_settled_last_24h()

        ctx = TaskMonitorContext(
            task_id=task_id,
            status=str(result.get("status") or ""),
            budget_usdc=budget,
            daily_spent_usdc=daily_spent,
            spend_level=result.get("spend_level"),
            payment_receipt=result.get("payment_receipt"),
            verification_report=result.get("verification_report"),
            error=result.get("error"),
        )
        alerts = evaluate_alerts(
            ctx,
            spend_alert_usdc=settings.monitor_spend_alert_usdc,
            daily_cap_usdc=settings.spend_daily_cap_usdc,
        )
        return MonitoringReport(task_id=task_id, alerts=alerts)


_agent: MonitoringAgent | None = None


def get_monitoring_agent() -> MonitoringAgent:
    global _agent
    if _agent is None:
        _agent = MonitoringAgent()
    return _agent
