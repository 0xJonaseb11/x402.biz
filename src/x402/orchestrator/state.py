from typing import Any, TypedDict


class TaskState(TypedDict, total=False):
    task_id: str
    status: str
    intent: str
    budget_usdc: str
    preferred_networks: list[str]
    candidates: list[dict[str, Any]]
    selected_provider: dict[str, Any] | None
    quote: dict[str, Any] | None
    payment_receipt: dict[str, Any] | None
    task_output: str | None
    spend_approved: bool
    spend_level: int | None
    approval_required: dict[str, Any] | None
    execution_manifest: dict[str, Any] | None
    output_artifact_uri: str | None
    verification_report: dict[str, Any] | None
    reputation_report: dict[str, Any] | None
    error: str | None
