from decimal import Decimal
from typing import Any
from uuid import UUID

from x404.db.repositories.tasks import TaskRepository
from x404.orchestrator.graph import orchestrator
from x404.orchestrator.state import TaskState


class TaskRunner:
    def __init__(self, repo: TaskRepository | None = None) -> None:
        self._repo = repo or TaskRepository()

    def run(self, task_id: UUID) -> dict[str, Any]:
        row = self._repo.get(task_id)
        if row is None:
            raise ValueError(f"task not found: {task_id}")

        initial: TaskState = {
            "task_id": str(task_id),
            "status": row["status"],
            "intent": row["intent"],
            "budget_usdc": str(row["budget_usdc"]),
            "preferred_networks": row.get("preferred_networks") or [],
        }

        result = orchestrator.invoke(initial)
        self._persist(task_id, result)
        return result

    def _persist(self, task_id: UUID, result: TaskState) -> None:
        fields: dict[str, Any] = {}
        if status := result.get("status"):
            fields["status"] = status
        for key in (
            "selected_provider",
            "quote",
            "payment_receipt",
            "output_artifact_uri",
            "verification_report",
            "error",
        ):
            if key in result and result[key] is not None:
                fields[key] = result[key]

        if fields:
            self._repo.update(task_id, fields)
            self._repo.append_event(task_id, f"task.{fields.get('status', 'updated')}", fields)


def default_preferred_networks() -> list[str]:
    return [
        "eip155:84532",
        "solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64",
    ]


from x404.util.money import normalize_budget
