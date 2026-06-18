from uuid import UUID

from x402_biz.db.client import get_supabase


class IdempotencyRepository:
    def __init__(self) -> None:
        self._db = get_supabase()

    def get_task_id(self, key: str) -> str | None:
        result = (
            self._db.table("idempotency_keys")
            .select("task_id")
            .eq("key", key)
            .maybe_single()
            .execute()
        )
        if result is None or not result.data:
            return None
        return result.data.get("task_id")

    def save(self, key: str, task_id: str | UUID) -> None:
        self._db.table("idempotency_keys").insert(
            {"key": key, "task_id": str(task_id)}
        ).execute()
