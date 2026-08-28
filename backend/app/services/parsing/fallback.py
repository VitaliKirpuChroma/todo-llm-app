"""Composite parser: Claude first, deterministic heuristic as the safety net."""

import logging
from datetime import datetime

from app.schemas.task import ParsedTask, ParseResult
from app.services.parsing.base import ParserUnavailableError, TaskParser

logger = logging.getLogger(__name__)

_MAX_TITLE_LENGTH = 200


class FallbackTaskParser:
    """Delegates to a primary parser and falls back when it is unavailable.

    Depends only on the TaskParser abstraction, so a different primary (or a
    different fallback) can be swapped in without touching this class. It is not
    itself a TaskParser: it returns the richer ParseResult that records which
    implementation answered.
    """

    def __init__(self, primary: TaskParser | None, fallback: TaskParser) -> None:
        self._primary = primary
        self._fallback = fallback

    def parse(self, text: str, now: datetime) -> ParseResult:
        if self._primary is not None:
            try:
                parsed = self._primary.parse(text, now)
                return ParseResult.from_parsed(parsed, source=self._primary.source)
            except ParserUnavailableError:
                logger.info("Falling back to the %s parser", self._fallback.source)

        try:
            parsed = self._fallback.parse(text, now)
        except ParserUnavailableError:
            # Every parser failed; a preview of the raw note still beats a 500.
            logger.warning("The %s parser failed too; echoing the note", self._fallback.source)
            parsed = ParsedTask(
                title=text.strip()[:_MAX_TITLE_LENGTH],
                description="",
                due_date=None,
                priority="medium",
            )
        return ParseResult.from_parsed(parsed, source=self._fallback.source)
