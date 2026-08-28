"""The parser abstraction every implementation depends on."""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import ClassVar

from app.schemas.task import ParsedTask, ParserSource


class ParserUnavailableError(RuntimeError):
    """A parser could not produce a result (network, auth, refusal, bad output).

    Domain-level on purpose: callers never have to import the Anthropic SDK to
    handle a failing LLM.
    """


class TaskParser(ABC):
    """Extracts structured task fields from a free-form sentence."""

    #: Identifies the implementation in the API response.
    source: ClassVar[ParserSource]

    @abstractmethod
    def parse(self, text: str, now: datetime) -> ParsedTask:
        """Parse `text`, resolving relative dates against `now`.

        `now` is injected rather than read from the clock so results are testable.
        Raises ParserUnavailableError when no result can be produced.
        """
