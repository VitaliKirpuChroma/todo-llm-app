"""Database access for tasks."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.task import Task


class TaskRepository:
    """CRUD over the tasks table. Keeps SQLAlchemy out of the service layer."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def list(self, completed: bool | None = None) -> list[Task]:
        """Tasks newest first, optionally filtered by completion state."""
        statement = select(Task).order_by(Task.created_at.desc(), Task.id.desc())
        if completed is not None:
            statement = statement.where(Task.completed.is_(completed))
        return list(self._session.scalars(statement))

    def get(self, task_id: int) -> Task | None:
        return self._session.get(Task, task_id)

    def add(self, task: Task) -> Task:
        self._session.add(task)
        self._session.commit()
        self._session.refresh(task)
        return task

    def save(self, task: Task) -> Task:
        """Flush pending changes on an already-tracked task."""
        self._session.commit()
        self._session.refresh(task)
        return task

    def delete(self, task: Task) -> None:
        self._session.delete(task)
        self._session.commit()
