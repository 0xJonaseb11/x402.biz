from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, HTTPException

from x404.db.repositories.tasks import TaskRepository
from x404.models.task import CreateTaskRequest, TaskEventResponse, TaskResponse
from x404.orchestrator.runner import TaskRunner, default_preferred_networks
from x404.util.money import normalize_budget

router = APIRouter(prefix="/v1/tasks", tags=["tasks"])


def get_repo() -> TaskRepository:
    return TaskRepository()


def get_runner() -> TaskRunner:
    return TaskRunner()


@router.post("", response_model=TaskResponse, status_code=201)
def create_task(body: CreateTaskRequest, background: BackgroundTasks) -> TaskResponse:
    repo = get_repo()
    networks = body.preferred_networks or default_preferred_networks()
    row = repo.create(
        intent=body.intent,
        budget_usdc=normalize_budget(body.budget_usdc),
        preferred_networks=networks,
    )
    background.add_task(get_runner().run_safe, UUID(row["id"]))
    return TaskResponse.from_row(row)


@router.get("/{task_id}", response_model=TaskResponse)
def get_task(task_id: UUID) -> TaskResponse:
    row = get_repo().get(task_id)
    if row is None:
        raise HTTPException(status_code=404, detail="task not found")
    return TaskResponse.from_row(row)


@router.get("/{task_id}/events", response_model=list[TaskEventResponse])
def list_task_events(task_id: UUID) -> list[TaskEventResponse]:
    repo = get_repo()
    if repo.get(task_id) is None:
        raise HTTPException(status_code=404, detail="task not found")
    events = repo.list_events(task_id)
    return [TaskEventResponse.model_validate(e) for e in events]
