from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class TaskStatus(StrEnum):
    DISCOVERING = "discovering"
    NEGOTIATING = "negotiating"
    AWAITING_APPROVAL = "awaiting_approval"
    PROCURING = "procuring"
    EXECUTING = "executing"
    VERIFYING = "verifying"
    SETTLING = "settling"
    COMPLETED = "completed"
    FAILED = "failed"


class CreateTaskRequest(BaseModel):
    intent: str = Field(min_length=1, max_length=4000)
    budget_usdc: Decimal = Field(gt=0, decimal_places=6)
    preferred_networks: list[str] = Field(default_factory=list)


class TaskResponse(BaseModel):
    id: UUID
    status: TaskStatus
    intent: str
    budget_usdc: Decimal
    preferred_networks: list[str]
    selected_provider: dict[str, Any] | None = None
    quote: dict[str, Any] | None = None
    payment_receipt: dict[str, Any] | None = None
    output_artifact_uri: str | None = None
    verification_report: dict[str, Any] | None = None
    error: str | None = None

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> "TaskResponse":
        return cls(
            id=row["id"],
            status=TaskStatus(row["status"]),
            intent=row["intent"],
            budget_usdc=Decimal(str(row["budget_usdc"])),
            preferred_networks=row.get("preferred_networks") or [],
            selected_provider=row.get("selected_provider"),
            quote=row.get("quote"),
            payment_receipt=row.get("payment_receipt"),
            output_artifact_uri=row.get("output_artifact_uri"),
            verification_report=row.get("verification_report"),
            error=row.get("error"),
        )


class TaskEventResponse(BaseModel):
    id: UUID
    task_id: UUID
    event_type: str
    payload: dict[str, Any]
    created_at: datetime

    @field_validator("created_at", mode="before")
    @classmethod
    def parse_created_at(cls, value: Any) -> Any:
        if isinstance(value, str):
            return value.replace("Z", "+00:00")
        return value


class RejectTaskRequest(BaseModel):
    reason: str = Field(default="spend rejected", max_length=500)
