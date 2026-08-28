"""Tests for the Anthropic-backed parser, driven by a fake SDK client."""

import logging
from datetime import datetime, timezone
from types import SimpleNamespace

import anthropic
import pytest

from app.schemas.task import ParsedTask
from app.services.parsing.base import ParserUnavailableError
from app.services.parsing.claude_parser import ClaudeTaskParser

NOW = datetime(2026, 8, 26, 9, 0, tzinfo=timezone.utc)

PARSED = ParsedTask(
    title="Call the dentist",
    description="Ask about the crown",
    due_date=datetime(2026, 8, 27, 15, 0, tzinfo=timezone.utc),
    priority="high",
)


class FakeMessages:
    """Stands in for `client.messages`: records the call and replays a result."""

    def __init__(self, response: object = None, error: Exception | None = None) -> None:
        self._response = response
        self._error = error
        self.kwargs: dict = {}

    def parse(self, **kwargs):
        self.kwargs = kwargs
        if self._error is not None:
            raise self._error
        return self._response


class FakeClient:
    def __init__(self, response: object = None, error: Exception | None = None) -> None:
        self.messages = FakeMessages(response, error)


def _build(
    response: object = None, error: Exception | None = None
) -> tuple[ClaudeTaskParser, FakeClient]:
    client = FakeClient(response, error)
    return ClaudeTaskParser(client, model="claude-opus-5"), client


def _response(parsed: ParsedTask | None, stop_reason: str = "end_turn") -> SimpleNamespace:
    return SimpleNamespace(parsed_output=parsed, stop_reason=stop_reason)


def _status_error(error_class: type, status_code: int) -> Exception:
    """Build an SDK status error without performing a real HTTP round trip."""
    response = SimpleNamespace(
        status_code=status_code, headers={}, request=SimpleNamespace()
    )
    return error_class("boom", response=response, body=None)


def test_returns_the_validated_structured_output():
    parser, _ = _build(_response(PARSED))

    result = parser.parse("call the dentist tomorrow at 3pm", NOW)

    assert result.title == "Call the dentist"
    assert result.description == "Ask about the crown"
    assert result.due_date == datetime(2026, 8, 27, 15, 0, tzinfo=timezone.utc)
    assert result.priority == "high"


def test_request_uses_structured_output_and_the_injected_clock():
    parser, client = _build(_response(PARSED))

    parser.parse("call the dentist", NOW)

    kwargs = client.messages.kwargs
    assert kwargs["model"] == "claude-opus-5"
    assert kwargs["output_format"] is ParsedTask
    # Thinking tokens count against this ceiling, so it has to leave real room.
    assert kwargs["max_tokens"] >= 16000
    assert kwargs["messages"] == [{"role": "user", "content": "call the dentist"}]
    # The prompt anchors relative dates to the caller's clock.
    assert "2026-08-26T09:00" in kwargs["system"]
    assert "Wednesday" in kwargs["system"]


def test_model_output_is_clamped_to_the_task_limits():
    oversized = ParsedTask(
        title="  " + "x" * 250, description="  spaced  ", due_date=None, priority="low"
    )
    parser, _ = _build(_response(oversized))

    result = parser.parse("anything", NOW)

    assert len(result.title) == 200
    assert result.description == "spaced"


def test_naive_due_date_takes_the_clock_timezone():
    naive = ParsedTask(
        title="Call the dentist",
        description="",
        due_date=datetime(2026, 8, 27, 15, 0),  # noqa: DTZ001  (naive on purpose)
        priority="medium",
    )
    parser, _ = _build(_response(naive))

    result = parser.parse("call the dentist tomorrow at 3pm", NOW)

    assert result.due_date == datetime(2026, 8, 27, 15, 0, tzinfo=timezone.utc)


def test_refusal_is_treated_as_unavailable():
    parser, _ = _build(_response(PARSED, stop_reason="refusal"))

    with pytest.raises(ParserUnavailableError):
        parser.parse("anything", NOW)


def test_truncated_response_is_treated_as_unavailable():
    parser, _ = _build(_response(PARSED, stop_reason="max_tokens"))

    with pytest.raises(ParserUnavailableError):
        parser.parse("anything", NOW)


def test_missing_structured_output_is_treated_as_unavailable():
    parser, _ = _build(_response(None))

    with pytest.raises(ParserUnavailableError):
        parser.parse("anything", NOW)


def test_empty_title_is_treated_as_unavailable():
    blank = ParsedTask(title="   ", description="", due_date=None, priority="medium")
    parser, _ = _build(_response(blank))

    with pytest.raises(ParserUnavailableError):
        parser.parse("anything", NOW)


def test_connection_error_is_translated_to_the_domain_error():
    parser, _ = _build(error=anthropic.APIConnectionError(request=SimpleNamespace()))

    with pytest.raises(ParserUnavailableError):
        parser.parse("anything", NOW)


@pytest.mark.parametrize(
    ("error_class", "status_code"),
    [
        (anthropic.AuthenticationError, 401),
        (anthropic.RateLimitError, 429),
        (anthropic.APIStatusError, 500),
    ],
)
def test_api_errors_are_translated_to_the_domain_error(error_class, status_code):
    parser, _ = _build(error=_status_error(error_class, status_code))

    with pytest.raises(ParserUnavailableError):
        parser.parse("anything", NOW)


def test_any_other_sdk_error_is_translated_to_the_domain_error():
    """The terminal `AnthropicError` branch keeps unlisted SDK errors off the 500 path."""
    response = SimpleNamespace(status_code=200, headers={}, request=SimpleNamespace())
    parser, _ = _build(error=anthropic.APIResponseValidationError(response, body=None))

    with pytest.raises(ParserUnavailableError):
        parser.parse("anything", NOW)


def test_failures_are_logged_without_the_prompt(caplog):
    caplog.set_level(logging.WARNING)
    parser, _ = _build(_response(PARSED, stop_reason="refusal"))

    with pytest.raises(ParserUnavailableError):
        parser.parse("call the dentist about the sk-ant-secret invoice", NOW)

    assert "Claude task parser unavailable" in caplog.text
    assert "sk-ant-secret" not in caplog.text
