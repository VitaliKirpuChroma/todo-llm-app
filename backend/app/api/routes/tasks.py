"""CRUD endpoints for tasks."""

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import get_task_service
from app.schemas.task import TaskCreate, TaskRead, TaskUpdate
from app.services.task_service import TaskNotFoundError, TaskService

router = APIRouter(prefix="/tasks", tags=["tasks"])

def _not_found() -> HTTPException:
    """A fresh exception per raise site; HTTPException carries per-request state."""
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")


@router.get("", response_model=list[TaskRead])
def list_tasks(
    completed: bool | None = Query(default=None),
    service: TaskService = Depends(get_task_service),
) -> list[TaskRead]:
    """All tasks, newest first, optionally filtered by completion state."""
    return service.list_tasks(completed=completed)


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreate,
    service: TaskService = Depends(get_task_service),
) -> TaskRead:
    return service.create_task(payload)


@router.patch("/{task_id}", response_model=TaskRead)
def update_task(
    task_id: int,
    payload: TaskUpdate,
    service: TaskService = Depends(get_task_service),
) -> TaskRead:
    """Partial update: only the fields present in the body are changed."""
    try:
        return service.update_task(task_id, payload)
    except TaskNotFoundError:
        raise _not_found() from None


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    service: TaskService = Depends(get_task_service),
) -> None:
    try:
        service.delete_task(task_id)
    except TaskNotFoundError:
        raise _not_found() from None
