from x402_biz.models.monitoring import MonitorAlert


class MonitorAlertResponse(MonitorAlert):
    task_id: str

    @classmethod
    def from_event(cls, row: dict) -> "MonitorAlertResponse":
        payload = row.get("payload") or {}
        return cls(
            task_id=str(row.get("task_id") or payload.get("task_id") or ""),
            code=str(payload.get("code") or ""),
            severity=str(payload.get("severity") or "info"),
            message=str(payload.get("message") or ""),
            detail=dict(payload.get("detail") or {}),
        )
