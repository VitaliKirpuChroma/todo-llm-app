"""Request/response schemas for tasks."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    model_validator,
)

from app.core.timeutils import to_api, to_storage

Priority = Literal["low", "medium", "high"]


def _strip(value: object) -> object:
    """Trim strings before length constraints are applied."""
    return value.strip() if isinstance(value, str) else value


# Title is validated after stripping, so "   " is rejected as empty.
Title = Annotated[str, BeforeValidator(_strip), Field(min_length=1, max_length=200)]
Description = Annotated[str, BeforeValidator(_strip), Field(max_length=2000)]

#: Datetime normalised to naive UTC on the way in.
StoredDatetime = Annotated[datetime, AfterValidator(to_storage)]
#: Datetime tagged as UTC on the way out, so clients get an explicit offset.
AwareDatetime = Annotated[datetime, AfterValidator(to_api)]


class TaskCreate(BaseModel):
    """Body of POST /api/tasks."""

    model_config = ConfigDict(extra="forbid")

    title: Title
    description: Description = ""
    due_date: StoredDatetime | None = None
    priority: Priority = "medium"


#: Only the due date may be cleared by sending an explicit null in a PATCH body.
_NULLABLE_UPDATE_FIELDS = frozenset({"due_date"})


class TaskUpdate(BaseModel):
    """Body of PATCH /api/tasks/{id}: every field is optional."""

    model_config = ConfigDict(extra="forbid")

    title: Title | None = None
    description: Description | None = None
    due_date: StoredDatetime | None = None
    priority: Priority | None = None
    completed: bool | None = None

    @model_validator(mode="after")
    def _reject_unclearable_nulls(self) -> "TaskUpdate":
        nulled = sorted(
            name
            for name in self.model_fields_set
            if getattr(self, name) is None and name not in _NULLABLE_UPDATE_FIELDS
        )
        if nulled:
            raise ValueError(f"these fields may not be null: {', '.join(nulled)}")
        return self


class TaskRead(BaseModel):
    """A task as returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    due_date: AwareDatetime | None
    priority: Priority
    completed: bool
    created_at: AwareDatetime
    updated_at: AwareDatetime
