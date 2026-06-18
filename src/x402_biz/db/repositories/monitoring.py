from typing import Any

from x402_biz.db.client import get_supabase


class MonitoringRepository:
    def __init__(self) -> None:
        self._db = get_supabase()

    def list_recent_alerts(self, limit: int = 50) -> list[dict[str, Any]]:
        result = (
            self._db.table("task_events")
            .select("*")
            .eq("event_type", "monitor.alert")
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return result.data or []
