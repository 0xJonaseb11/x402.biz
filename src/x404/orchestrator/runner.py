import logging
from typing import Any
from uuid import UUID

from x404.db.repositories.payments import PaymentRepository
from x404.db.repositories.tasks import TaskRepository
from x404.orchestrator.graph import orchestrator
from x404.orchestrator.state import TaskState

logger = logging.getLogger(__name__)


class TaskRunner:
    def __init__(
        self,
        repo: TaskRepository | None = None,
        payments: PaymentRepository | None = None,
    ) -> None:
        self._repo = repo or TaskRepository()
        self._payments = payments or PaymentRepository()

    def run_safe(self, task_id: UUID) -> None:
        try:
            self.run(task_id)
        except Exception as exc:
            logger.exception("task orchestration failed task_id=%s", task_id)
            message = str(exc)[:500]
            self._repo.update(task_id, {"status": "failed", "error": message})
            self._repo.append_event(task_id, "task.failed", {"error": message})

    def run(self, task_id: UUID) -> dict[str, Any]:
        row = self._repo.get(task_id)
        if row is None:
            raise ValueError(f"task not found: {task_id}")

        self._repo.append_event(task_id, "task.orchestrator_started", {})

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
        candidates = result.get("candidates")
        if candidates:
            self._repo.append_event(
                task_id,
                "task.discovered",
                {"count": len(candidates), "top": candidates[0] if candidates else None},
            )

        provider = result.get("selected_provider")
        if provider:
            self._repo.append_event(task_id, "task.provider_selected", {"selected_provider": provider})

        receipt = result.get("payment_receipt")
        if receipt and result.get("task_id"):
            try:
                self._payments.create(
                    UUID(str(task_id)),
                    receipt,
                    quote=result.get("quote"),
                    provider=provider,
                )
                self._repo.append_event(
                    task_id,
                    "task.payment_settled" if receipt.get("success") else "task.payment_failed",
                    {"tx_signature": receipt.get("tx_signature"), "network": receipt.get("network")},
                )
            except Exception:
                logger.exception("failed to persist payment task_id=%s", task_id)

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
            status = fields.get("status")
            if status in ("completed", "failed"):
                self._repo.append_event(task_id, f"task.{status}", fields)


def default_preferred_networks() -> list[str]:
    return [
        "eip155:84532",
        "solana:EtWTRABZaYq6iMfeYKouRu166qD8XyW1x9BqdK9bWf64",
    ]
