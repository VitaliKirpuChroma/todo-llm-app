"""Dependency-injection wiring: the single place that picks concrete implementations."""

from collections.abc import Callable
from datetime import datetime
from functools import lru_cache
from zoneinfo import ZoneInfo

import anthropic
from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.repositories.task_repository import TaskRepository
from app.services.parsing.claude_parser import ClaudeTaskParser
from app.services.parsing.fallback import FallbackTaskParser
from app.services.parsing.heuristic_parser import HeuristicTaskParser
from app.services.task_service import TaskService

#: Fail fast instead of holding a request open on a slow API.
_LLM_TIMEOUT_SECONDS = 15.0
_LLM_MAX_RETRIES = 1


#: Reads the current time in a zone; injected so tests can pin it.
Clock = Callable[[ZoneInfo | None], datetime]


def _now(zone: ZoneInfo | None) -> datetime:
    """Current aware time in `zone`, or the server's local time without one."""
    return datetime.now(tz=zone) if zone is not None else datetime.now().astimezone()


def get_now() -> Clock:
    return _now


def get_task_repository(db: Session = Depends(get_db)) -> TaskRepository:
    return TaskRepository(db)


def get_task_service(
    repository: TaskRepository = Depends(get_task_repository),
) -> TaskService:
    return TaskService(repository)


@lru_cache(maxsize=1)
def _build_task_parser() -> FallbackTaskParser:
    """Build the parser once; the Anthropic client is reusable and thread-safe."""
    settings: Settings = get_settings()
    heuristic = HeuristicTaskParser()
    if not settings.llm_configured:
        return FallbackTaskParser(primary=None, fallback=heuristic)

    client = anthropic.Anthropic(
        api_key=settings.anthropic_api_key,
        timeout=_LLM_TIMEOUT_SECONDS,
        max_retries=_LLM_MAX_RETRIES,
    )
    return FallbackTaskParser(
        primary=ClaudeTaskParser(client, settings.anthropic_model),
        fallback=heuristic,
    )


def get_task_parser() -> FallbackTaskParser:
    return _build_task_parser()
