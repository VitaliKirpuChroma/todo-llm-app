"""Tests for the offline parser. `now` is fixed, so every assertion is exact."""

from datetime import datetime, timezone

import pytest

from app.services.parsing.heuristic_parser import HeuristicTaskParser

# A Wednesday.
NOW = datetime(2026, 8, 26, 9, 0, tzinfo=timezone.utc)


@pytest.fixture()
def parser() -> HeuristicTaskParser:
    return HeuristicTaskParser()


def test_now_is_a_wednesday():
    assert NOW.strftime("%A") == "Wednesday"


def test_tomorrow_at_a_clock_time(parser):
    result = parser.parse("call the dentist tomorrow at 3pm", NOW)

    assert result.title == "Call the dentist"
    assert result.due_date == datetime(2026, 8, 27, 15, 0, tzinfo=timezone.utc)
    assert result.priority == "medium"


def test_next_weekday_at_noon(parser):
    result = parser.parse("submit the report next monday at noon", NOW)

    assert result.title == "Submit the report"
    assert result.due_date == datetime(2026, 8, 31, 12, 0, tzinfo=timezone.utc)


def test_bare_weekday_uses_the_default_time(parser):
    result = parser.parse("water the plants on friday", NOW)

    assert result.title == "Water the plants"
    assert result.due_date == datetime(2026, 8, 28, 9, 0, tzinfo=timezone.utc)


def test_tonight_means_eight_in_the_evening(parser):
    result = parser.parse("remind me to call mom tonight", NOW)

    assert result.title == "Call mom"
    assert result.due_date == datetime(2026, 8, 26, 20, 0, tzinfo=timezone.utc)


def test_midnight_today(parser):
    result = parser.parse("back up the laptop today at midnight", NOW)

    assert result.due_date == datetime(2026, 8, 26, 0, 0, tzinfo=timezone.utc)


def test_urgency_cue_raises_priority(parser):
    result = parser.parse("urgent: pay rent", NOW)

    assert result.title == "Pay rent"
    assert result.priority == "high"
    assert result.due_date is None


def test_exclamation_marks_raise_priority(parser):
    assert parser.parse("fix the build!!", NOW).priority == "high"


def test_no_rush_lowers_priority(parser):
    result = parser.parse("sort out the photo archive, no rush", NOW)

    assert result.title == "Sort out the photo archive"
    assert result.priority == "low"


def test_plain_text_has_no_due_date(parser):
    result = parser.parse("buy milk", NOW)

    assert result.title == "Buy milk"
    assert result.due_date is None
    assert result.priority == "medium"
    assert result.description == ""


def test_title_falls_back_to_the_original_text(parser):
    """A note that is nothing but a date still needs a usable title."""
    result = parser.parse("tomorrow", NOW)

    assert result.title == "Tomorrow"
    assert result.due_date == datetime(2026, 8, 27, 9, 0, tzinfo=timezone.utc)
