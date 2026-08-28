"""Tests for the composite parser and the /api/tasks/parse endpoint."""

from datetime import datetime, timezone
from typing import ClassVar
from zoneinfo import ZoneInfo

import pytest

from app.api.deps import get_now, get_task_parser
from app.main import app
from app.schemas.task import ParsedTask, ParserSource
from app.services.parsing.base import ParserUnavailableError, TaskParser
from app.services.parsing.fallback import FallbackTaskParser
from app.services.parsing.heuristic_parser import HeuristicTaskParser

NOW = datetime(2026, 8, 26, 9, 0, tzinfo=timezone.utc)
#: Midday UTC, so the same instant is still 2026-08-26 in the Americas.
PINNED = datetime(2026, 8, 26, 12, 0, tzinfo=timezone.utc)


class StubClaudeParser(TaskParser):
    """A TaskParser that answers or fails on command."""

    source: ClassVar[ParserSource] = "claude"

    def __init__(self, result: ParsedTask | None = None) -> None:
        self._result = result

    def parse(self, text: str, now: datetime) -> ParsedTask:
        if self._result is None:
            raise ParserUnavailableError("stubbed failure")
        return self._result


class UnavailableParser(TaskParser):
    """A TaskParser that never answers, in either role."""

    source: ClassVar[ParserSource] = "heuristic"

    def parse(self, text: str, now: datetime) -> ParsedTask:
        raise ParserUnavailableError("stubbed failure")


def test_composite_prefers_the_primary_parser():
    parsed = ParsedTask(
        title="Call the dentist", description="", due_date=None, priority="high"
    )
    parser = FallbackTaskParser(StubClaudeParser(parsed), HeuristicTaskParser())

    result = parser.parse("call the dentist", NOW)

    assert result.source == "claude"
    assert result.priority == "high"


def test_composite_falls_back_when_the_primary_is_unavailable():
    parser = FallbackTaskParser(StubClaudeParser(), HeuristicTaskParser())

    result = parser.parse("call the dentist tomorrow at 3pm", NOW)

    assert result.source == "heuristic"
    assert result.title == "Call the dentist"
    assert result.due_date == datetime(2026, 8, 27, 15, 0, tzinfo=timezone.utc)


def test_composite_skips_the_primary_when_none_is_configured():
    parser = FallbackTaskParser(primary=None, fallback=HeuristicTaskParser())

    assert parser.parse("buy milk", NOW).source == "heuristic"


def test_composite_echoes_the_note_when_the_fallback_fails_too():
    parser = FallbackTaskParser(StubClaudeParser(), UnavailableParser())

    result = parser.parse("  call the dentist tomorrow at 3pm  ", NOW)

    assert result.source == "heuristic"
    assert result.title == "call the dentist tomorrow at 3pm"
    assert result.due_date is None
    assert result.priority == "medium"


@pytest.fixture()
def heuristic_client(client):
    """The API client with the parser dependency pinned to the offline path."""
    app.dependency_overrides[get_task_parser] = lambda: FallbackTaskParser(
        primary=None, fallback=HeuristicTaskParser()
    )
    yield client
    app.dependency_overrides.pop(get_task_parser, None)


@pytest.fixture()
def pinned_clock():
    """Pin the endpoint's clock; UTC stands in for the server's local zone."""

    def clock(zone: ZoneInfo | None) -> datetime:
        return PINNED.astimezone(zone or timezone.utc)

    app.dependency_overrides[get_now] = lambda: clock
    yield
    app.dependency_overrides.pop(get_now, None)


def test_parse_endpoint_returns_the_preview(heuristic_client):
    response = heuristic_client.post(
        "/api/tasks/parse", json={"text": "urgent: pay rent tomorrow at 3pm"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "Pay rent"
    assert body["priority"] == "high"
    assert body["description"] == ""
    assert body["source"] == "heuristic"
    assert body["due_date"] is not None


def test_parse_endpoint_does_not_create_a_task(heuristic_client):
    heuristic_client.post("/api/tasks/parse", json={"text": "buy milk"})

    assert heuristic_client.get("/api/tasks").json() == []


def test_parse_endpoint_rejects_overlong_text(heuristic_client):
    response = heuristic_client.post("/api/tasks/parse", json={"text": "x" * 501})

    assert response.status_code == 422


def test_parse_endpoint_rejects_blank_text(heuristic_client):
    assert heuristic_client.post("/api/tasks/parse", json={"text": "   "}).status_code == 422


def test_parse_endpoint_rejects_unknown_fields(heuristic_client):
    response = heuristic_client.post(
        "/api/tasks/parse", json={"text": "buy milk", "model": "other"}
    )

    assert response.status_code == 422


def test_relative_dates_resolve_in_the_client_timezone(heuristic_client, pinned_clock):
    """08:00 in New York on the pinned instant, so "tomorrow" is 2026-08-27 there."""
    response = heuristic_client.post(
        "/api/tasks/parse",
        json={"text": "call the dentist tomorrow at 3pm", "timezone": "America/New_York"},
    )

    assert response.status_code == 200
    assert response.json()["due_date"] == "2026-08-27T15:00:00-04:00"


def test_an_unknown_timezone_falls_back_to_the_server_clock(heuristic_client, pinned_clock):
    response = heuristic_client.post(
        "/api/tasks/parse",
        json={"text": "call the dentist tomorrow at 3pm", "timezone": "Mars/Olympus_Mons"},
    )

    assert response.status_code == 200
    assert response.json()["due_date"] == "2026-08-27T15:00:00Z"


def test_parse_endpoint_rejects_an_overlong_timezone(heuristic_client):
    response = heuristic_client.post(
        "/api/tasks/parse", json={"text": "buy milk", "timezone": "x" * 65}
    )

    assert response.status_code == 422
