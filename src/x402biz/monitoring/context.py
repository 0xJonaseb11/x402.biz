from dataclasses import dataclass
from decimal import Decimal
from typing import Any


@dataclass(frozen=True)
class TaskMonitorContext:
    task_id: str
    status: str
    budget_usdc: Decimal
    daily_spent_usdc: Decimal
    spend_level: int | None = None
    payment_receipt: dict[str, Any] | None = None
    verification_report: dict[str, Any] | None = None
    error: str | None = None
