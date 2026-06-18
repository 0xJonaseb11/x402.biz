import logging
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Query

from x402_biz.db.repositories.idempotency import IdempotencyRepository
from x402_biz.db.repositories.tasks import TaskRepository
from x402_biz.gateway.auth import Role, require_roles
from x402_biz.models.task import (
    CreateTaskRequest,
    RejectTaskRequest,
    TaskEventResponse,
    TaskResponse,
    TaskStatus,
)
from x402_biz.orchestrator.runner import TaskRunner, default_preferred_networks
from x402_biz.util.money import normalize_budget

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/tasks", tags=["tasks"])

read_access = require_roles(Role.AGENT, Role.HUMAN)
agent_access = require_roles(Role.AGENT, Role.HUMAN)
human_access = require_roles(Role.HUMAN)


def get_repo() -> TaskRepository:
    return TaskRepository()


def get_runner() -> TaskRunner:
    return TaskRunner()


def get_idempotency_repo() -> IdempotencyRepository:
    return IdempotencyRepository()


@router.post(
    "",
    response_model=TaskResponse,
    status_code=201,
    dependencies=[Depends(agent_access)],
)
def create_task(
    body: CreateTaskRequest,
    background: BackgroundTasks,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> TaskResponse:
    repo = get_repo()

    idem = get_idempotency_repo() if idempotency_key else None
    if idem and idempotency_key:
        existing_id = idem.get_task_id(idempotency_key)
        if existing_id:
            existing = repo.get(UUID(existing_id))
            if existing is not None:
                return TaskResponse.from_row(existing)

    networks = body.preferred_networks or default_preferred_networks()
    row = repo.create(
        intent=body.intent,
        budget_usdc=normalize_budget(body.budget_usdc),
        preferred_networks=networks,
    )

    if idem and idempotency_key:
        try:
            idem.save(idempotency_key, row["id"])
        except Exception:
            logger.exception("failed to persist idempotency key")

    background.add_task(get_runner().run_safe, UUID(row["id"]))
    return TaskResponse.from_row(row)


@router.get("", response_model=list[TaskResponse], dependencies=[Depends(read_access)])
def list_tasks(
    status: TaskStatus | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
) -> list[TaskResponse]:
    status_filter = status.value if status is not None else None
    rows = get_repo().list_recent(limit=limit, status=status_filter)
    return [TaskResponse.from_row(row) for row in rows]


@router.get(
    "/approvals",
    response_model=list[TaskResponse],
    dependencies=[Depends(human_access)],
)
def list_approval_inbox(limit: int = Query(default=50, ge=1, le=200)) -> list[TaskResponse]:
    rows = get_repo().list_by_status(TaskStatus.AWAITING_APPROVAL, limit=limit)
    return [TaskResponse.from_row(row) for row in rows]


@router.get("/{task_id}", response_model=TaskResponse, dependencies=[Depends(read_access)])
def get_task(task_id: UUID) -> TaskResponse:
    row = get_repo().get(task_id)
    if row is None:
        raise HTTPException(status_code=404, detail="task not found")
    return TaskResponse.from_row(row)


@router.get(
    "/{task_id}/events",
    response_model=list[TaskEventResponse],
    dependencies=[Depends(read_access)],
)
def list_task_events(task_id: UUID) -> list[TaskEventResponse]:
    repo = get_repo()
    if repo.get(task_id) is None:
        raise HTTPException(status_code=404, detail="task not found")
    events = repo.list_events(task_id)
    return [TaskEventResponse.model_validate(e) for e in events]


@router.post(
    "/{task_id}/approve",
    response_model=TaskResponse,
    dependencies=[Depends(human_access)],
)
def approve_task(task_id: UUID, background: BackgroundTasks) -> TaskResponse:
    repo = get_repo()
    row = repo.get(task_id)
    if row is None:
        raise HTTPException(status_code=404, detail="task not found")
    if row["status"] != "awaiting_approval":
        raise HTTPException(status_code=409, detail="task is not awaiting approval")
    background.add_task(get_runner().run_safe_approved, task_id)
    return TaskResponse.from_row(row)


@router.post(
    "/{task_id}/reject",
    response_model=TaskResponse,
    dependencies=[Depends(human_access)],
)
def reject_task(task_id: UUID, body: RejectTaskRequest) -> TaskResponse:
    runner = get_runner()
    try:
        runner.reject(task_id, body.reason)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    row = get_repo().get(task_id)
    if row is None:
        raise HTTPException(status_code=404, detail="task not found")
    return TaskResponse.from_row(row)
