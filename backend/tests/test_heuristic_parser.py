"""Tests for the offline parser. `now` is fixed, so every assertion is exact."""

from datetime import datetime, timezone

import pytest

from app.services.parsing.heuristic_parser import HeuristicTaskParser

# 2026-08-26 is a Wednesday, which is what the weekday expectations below assume.
NOW = datetime(2026, 8, 26, 9, 0, tzinfo=timezone.utc)


@pytest.fixture()
def parser() -> HeuristicTaskParser:
    return HeuristicTaskParser()


def test_tomorrow_at_a_clock_time(parser):
    result = parser.parse("call the dentist tomorrow at 3pm", NOW)

    assert result.title == "Call the dentist"
    assert result.due_date == datetime(2026, 8, 27, 15, 0, tzinfo=timezone.utc)
    assert result.priority == "medium"


def test_next_weekday_at_noon(parser):
    """"next monday" is the Monday after the upcoming one: a week past 2026-08-31."""
    result = parser.parse("submit the report next monday at noon", NOW)

    assert result.title == "Submit the report"
    assert result.due_date == datetime(2026, 9, 7, 12, 0, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # From Wednesday: two days to the upcoming Friday, nine to the next one.
        ("water the plants friday", datetime(2026, 8, 28, 9, 0, tzinfo=timezone.utc)),
        ("water the plants on friday", datetime(2026, 8, 28, 9, 0, tzinfo=timezone.utc)),
        ("water the plants next friday", datetime(2026, 9, 4, 9, 0, tzinfo=timezone.utc)),
    ],
)
def test_the_weekday_qualifier_shifts_the_week(parser, text, expected):
    result = parser.parse(text, NOW)

    assert result.title == "Water the plants"
    assert result.due_date == expected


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


def test_a_bare_number_after_at_is_not_a_time(parser):
    result = parser.parse("look at 3 apartments", NOW)

    assert result.title == "Look at 3 apartments"
    assert result.due_date is None


def test_a_time_already_past_rolls_to_the_next_day(parser):
    """NOW is 09:00, so "at 8am" can only mean tomorrow morning."""
    result = parser.parse("take the bins out at 8am", NOW)

    assert result.title == "Take the bins out"
    assert result.due_date == datetime(2026, 8, 27, 8, 0, tzinfo=timezone.utc)


def test_a_time_still_to_come_stays_on_today(parser):
    result = parser.parse("take the bins out at 10am", NOW)

    assert result.due_date == datetime(2026, 8, 26, 10, 0, tzinfo=timezone.utc)


def test_stripping_phrases_does_not_leave_punctuation_residue(parser):
    result = parser.parse("remind me to submit taxes next monday at noon, it is urgent", NOW)

    assert result.title == "Submit taxes"
    assert result.priority == "high"
    assert result.due_date == datetime(2026, 9, 7, 12, 0, tzinfo=timezone.utc)


def test_title_falls_back_to_the_original_text(parser):
    """A note that is nothing but a date still needs a usable title."""
    result = parser.parse("tomorrow", NOW)

    assert result.title == "Tomorrow"
    assert result.due_date == datetime(2026, 8, 27, 9, 0, tzinfo=timezone.utc)
