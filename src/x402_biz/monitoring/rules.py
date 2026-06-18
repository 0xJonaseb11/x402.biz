from decimal import Decimal

from x402_biz.models.monitoring import MonitorAlert
from x402_biz.monitoring.context import TaskMonitorContext


def evaluate_alerts(
    ctx: TaskMonitorContext,
    *,
    spend_alert_usdc: Decimal,
    daily_cap_usdc: Decimal,
    daily_cap_warn_ratio: Decimal = Decimal("0.8"),
) -> list[MonitorAlert]:
    alerts: list[MonitorAlert] = []

    receipt = ctx.payment_receipt
    if receipt is not None and not receipt.get("success"):
        alerts.append(
            MonitorAlert(
                code="payment_failure",
                severity="critical",
                message="x402 payment did not settle successfully",
                detail={
                    "network": receipt.get("network"),
                    "tx_signature": receipt.get("tx_signature"),
                },
            )
        )

    verification = ctx.verification_report
    if verification is not None and not verification.get("passed"):
        alerts.append(
            MonitorAlert(
                code="verification_failure",
                severity="critical",
                message="independent verification failed",
                detail={"checks": verification.get("checks", [])},
            )
        )

    if ctx.status == "failed":
        alerts.append(
            MonitorAlert(
                code="task_failure",
                severity="warning",
                message="task ended in failed state",
                detail={"error": ctx.error},
            )
        )

    if receipt and receipt.get("success"):
        amount = Decimal(str(receipt.get("amount_usdc") or "0"))
        if amount >= spend_alert_usdc:
            alerts.append(
                MonitorAlert(
                    code="spend_spike",
                    severity="warning",
                    message=(
                        f"task payment {amount} USDC exceeds alert threshold {spend_alert_usdc}"
                    ),
                    detail={"amount_usdc": str(amount), "threshold_usdc": str(spend_alert_usdc)},
                )
            )

    if ctx.daily_spent_usdc >= daily_cap_usdc * daily_cap_warn_ratio:
        alerts.append(
            MonitorAlert(
                code="daily_spend_pressure",
                severity="warning",
                message="rolling 24h spend approaching daily cap",
                detail={
                    "daily_spent_usdc": str(ctx.daily_spent_usdc),
                    "daily_cap_usdc": str(daily_cap_usdc),
                },
            )
        )

    if ctx.spend_level == 3:
        alerts.append(
            MonitorAlert(
                code="high_spend_tier",
                severity="info",
                message="level 3 human-approved spend tier",
                detail={"spend_level": ctx.spend_level},
            )
        )

    return alerts
