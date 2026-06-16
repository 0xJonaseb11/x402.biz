from typing import Any

from pydantic import BaseModel, Field


class MonitorAlert(BaseModel):
    code: str
    severity: str = Field(pattern="^(info|warning|critical)$")
    message: str
    detail: dict[str, Any] = Field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")


class MonitoringReport(BaseModel):
    task_id: str
    alerts: list[MonitorAlert] = Field(default_factory=list)

    @property
    def has_alerts(self) -> bool:
        return len(self.alerts) > 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "alerts": [a.to_dict() for a in self.alerts],
            "alert_count": len(self.alerts),
        }
