import logging
from typing import Any
from uuid import UUID

from x402_biz.db.repositories.contracts import ContractRepository
from x402_biz.db.repositories.payments import PaymentRepository
from x402_biz.db.repositories.tasks import TaskRepository
from x402_biz.orchestrator import nodes
from x402_biz.orchestrator.graph import orchestrator
from x402_biz.orchestrator.pipeline import POST_APPROVAL_PIPELINE
from x402_biz.orchestrator.state import TaskState

logger = logging.getLogger(__name__)


class TaskRunner:
    def __init__(
        self,
        repo: TaskRepository | None = None,
        payments: PaymentRepository | None = None,
        contracts: ContractRepository | None = None,
    ) -> None:
        self._repo = repo or TaskRepository()
        self._payments = payments or PaymentRepository()
        self._contracts = contracts or ContractRepository()

    def run_safe(self, task_id: UUID) -> None:
        try:
            self.run(task_id)
        except Exception as exc:
            logger.exception("task orchestration failed task_id=%s", task_id)
            message = str(exc)[:500]
            self._repo.update(task_id, {"status": "failed", "error": message})
            self._repo.append_event(task_id, "task.failed", {"error": message})

    def run_safe_approved(self, task_id: UUID) -> None:
        try:
            self.resume_approved(task_id)
        except Exception as exc:
            logger.exception("task resume failed task_id=%s", task_id)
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

    def resume_approved(self, task_id: UUID) -> dict[str, Any]:
        row = self._repo.get(task_id)
        if row is None:
            raise ValueError(f"task not found: {task_id}")
        if row["status"] != "awaiting_approval":
            raise ValueError(f"task {task_id} is not awaiting approval")

        state = self._state_from_row(row, task_id, spend_approved=True)
        self._repo.append_event(task_id, "task.approved", {})
        result = self._run_pipeline(state, POST_APPROVAL_PIPELINE)
        self._persist(task_id, result)
        return result

    def reject(self, task_id: UUID, reason: str = "spend rejected") -> dict[str, Any]:
        row = self._repo.get(task_id)
        if row is None:
            raise ValueError(f"task not found: {task_id}")
        if row["status"] != "awaiting_approval":
            raise ValueError(f"task {task_id} is not awaiting approval")

        result: TaskState = {
            **self._state_from_row(row, task_id),
            "status": "failed",
            "error": reason[:500],
        }
        self._repo.update(task_id, {"status": "failed", "error": reason[:500]})
        self._repo.append_event(task_id, "task.rejected", {"reason": reason[:500]})
        self._repo.append_event(task_id, "task.failed", {"error": reason[:500]})
        return result

    def _state_from_row(
        self,
        row: dict[str, Any],
        task_id: UUID,
        spend_approved: bool = False,
    ) -> TaskState:
        return {
            "task_id": str(task_id),
            "status": row["status"],
            "intent": row["intent"],
            "budget_usdc": str(row["budget_usdc"]),
            "preferred_networks": row.get("preferred_networks") or [],
            "selected_provider": row.get("selected_provider"),
            "quote": row.get("quote"),
            "spend_approved": spend_approved,
        }

    def _run_pipeline(self, state: TaskState, steps: tuple[str, ...]) -> TaskState:
        current = dict(state)
        for step in steps:
            fn = getattr(nodes, step)
            current.update(fn(current))
            if current.get("status") == "failed":
                current.update(nodes.fail_node(current))
                break
        return current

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
            self._repo.append_event(
                task_id,
                "task.provider_selected",
                {"selected_provider": provider},
            )

        quote = result.get("quote")
        if quote and provider:
            try:
                contract = self._contracts.create_from_quote(
                    UUID(str(task_id)),
                    quote,
                    intent=result.get("intent"),
                    provider=provider,
                )
                self._repo.append_event(
                    task_id,
                    "task.contract_signed",
                    {
                        "contract_id": contract["id"],
                        "provider_url": contract["provider_url"],
                        "price_usdc": str(contract["price_usdc"]),
                        "network": contract["network"],
                    },
                )
            except Exception:
                logger.exception("failed to persist contract task_id=%s", task_id)

        if result.get("status") == "awaiting_approval":
            self._repo.append_event(
                task_id,
                "task.awaiting_approval",
                result.get("approval_required") or {},
            )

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
                    {
                        "tx_signature": receipt.get("tx_signature"),
                        "network": receipt.get("network"),
                    },
                )
            except Exception:
                logger.exception("failed to persist payment task_id=%s", task_id)

        manifest = result.get("execution_manifest")
        if manifest:
            self._repo.append_event(
                task_id,
                "task.executed",
                {"artifact_uri": result.get("output_artifact_uri"), "manifest": manifest},
            )

        verification = result.get("verification_report")
        if verification:
            event = "task.verified" if verification.get("passed") else "task.verification_failed"
            self._repo.append_event(task_id, event, verification)

        self._handle_refund(task_id, result)

        reputation = result.get("reputation_report")
        if reputation:
            self._repo.append_event(task_id, "task.reputation_updated", reputation)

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

        self._monitor(task_id, result)

    def _handle_refund(self, task_id: UUID, result: TaskState) -> None:
        from x402_biz.payments.refund import build_refund_claim, evaluate_refund

        decision = evaluate_refund(dict(result))
        if not decision.refund:
            return

        reason = decision.reason or "compensating_action"
        try:
            payment = self._payments.mark_refund_requested(UUID(str(task_id)), reason)
        except Exception:
            logger.exception("failed to mark refund task_id=%s", task_id)
            return

        if payment is None:
            return

        claim = build_refund_claim(task_id, result.get("payment_receipt") or {}, reason)
        self._repo.append_event(task_id, "task.refund_requested", claim)

    def _monitor(self, task_id: UUID, result: TaskState) -> None:
        from x402_biz.monitoring.agent import get_monitoring_agent

        payload = dict(result)
        payload.setdefault("task_id", str(task_id))
        report = get_monitoring_agent().analyze_task(payload)
        if not report.has_alerts:
            return
        for alert in report.alerts:
            self._repo.append_event(
                task_id,
                "monitor.alert",
                {**alert.to_dict(), "task_id": str(task_id)},
            )


def default_preferred_networks() -> list[str]:
    from x402_biz.networks import DEFAULT_TESTNET_NETWORKS

    return list(DEFAULT_TESTNET_NETWORKS)
