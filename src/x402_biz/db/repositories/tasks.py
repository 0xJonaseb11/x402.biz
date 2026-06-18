from decimal import Decimal
from typing import Any
from uuid import UUID

from x402_biz.db.client import get_supabase


class TaskRepository:
    def __init__(self) -> None:
        self._db = get_supabase()

    def create(
        self,
        intent: str,
        budget_usdc: Decimal,
        preferred_networks: list[str],
    ) -> dict[str, Any]:
        row = {
            "intent": intent,
            "budget_usdc": str(budget_usdc),
            "preferred_networks": preferred_networks,
            "status": "discovering",
        }
        result = self._db.table("tasks").insert(row).execute()
        task = result.data[0]
        self.append_event(task["id"], "task.created", {"intent": intent})
        return task

    def get(self, task_id: UUID) -> dict[str, Any] | None:
        result = (
            self._db.table("tasks")
            .select("*")
            .eq("id", str(task_id))
            .maybe_single()
            .execute()
        )
        if result is None:
            return None
        return result.data

    def update(self, task_id: UUID, fields: dict[str, Any]) -> dict[str, Any]:
        result = self._db.table("tasks").update(fields).eq("id", str(task_id)).execute()
        return result.data[0]

    def append_event(self, task_id: str | UUID, event_type: str, payload: dict[str, Any]) -> None:
        self._db.table("task_events").insert(
            {
                "task_id": str(task_id),
                "event_type": event_type,
                "payload": payload,
            }
        ).execute()

    def list_events(self, task_id: UUID) -> list[dict[str, Any]]:
        result = (
            self._db.table("task_events")
            .select("*")
            .eq("task_id", str(task_id))
            .order("created_at")
            .execute()
        )
        return result.data or []

    def list_by_status(self, status: str, *, limit: int = 50) -> list[dict[str, Any]]:
        result = (
            self._db.table("tasks")
            .select("*")
            .eq("status", status)
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return result.data or []

    def list_recent(
        self,
        *,
        limit: int = 50,
        status: str | None = None,
    ) -> list[dict[str, Any]]:
        query = (
            self._db.table("tasks")
            .select("*")
            .order("created_at", desc=True)
            .limit(limit)
        )
        if status is not None:
            query = query.eq("status", status)
        result = query.execute()
        return result.data or []
