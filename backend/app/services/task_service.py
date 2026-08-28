"""Task use-cases. Knows nothing about HTTP status codes or SQLAlchemy."""

from app.models.task import Task
from app.repositories.task_repository import TaskRepository
from app.schemas.task import TaskCreate, TaskUpdate


class TaskNotFoundError(LookupError):
    """Raised when an operation targets a task id that does not exist."""


class TaskService:
    """Turns validated input into persisted tasks."""

    def __init__(self, repository: TaskRepository) -> None:
        self._repository = repository

    def list_tasks(self, completed: bool | None = None) -> list[Task]:
        return self._repository.list(completed=completed)

    def create_task(self, data: TaskCreate) -> Task:
        return self._repository.add(Task(**data.model_dump()))

    def update_task(self, task_id: int, data: TaskUpdate) -> Task:
        task = self._require(task_id)
        # exclude_unset keeps PATCH partial: absent fields are left untouched.
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(task, field, value)
        return self._repository.save(task)

    def delete_task(self, task_id: int) -> None:
        self._repository.delete(self._require(task_id))

    def _require(self, task_id: int) -> Task:
        task = self._repository.get(task_id)
        if task is None:
            raise TaskNotFoundError(task_id)
        return task
