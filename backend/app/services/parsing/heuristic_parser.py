"""Offline parser: deterministic regex rules, no network, no dependencies on Claude.

Deliberately modest - it is a fallback that keeps the feature usable without an
API key, not a competitor to the model.
"""

import re
from datetime import date, datetime, time, timedelta
from re import Pattern
from typing import ClassVar

from dateutil.relativedelta import FR, MO, SA, SU, TH, TU, WE, relativedelta

from app.schemas.task import ParsedTask, ParserSource, Priority
from app.services.parsing.base import TaskParser

_WEEKDAYS = {
    "monday": MO,
    "tuesday": TU,
    "wednesday": WE,
    "thursday": TH,
    "friday": FR,
    "saturday": SA,
    "sunday": SU,
}

#: Used when a day is named without a time of day.
_DEFAULT_TIME = time(9, 0)
_EVENING = time(20, 0)
_MAX_TITLE_LENGTH = 200

_NOON_RE = re.compile(r"\b(?:at\s+)?noon\b", re.IGNORECASE)
_MIDNIGHT_RE = re.compile(r"\b(?:at\s+)?midnight\b", re.IGNORECASE)
# "at 3pm", "at 15:00", "at 7:30 am". The lookahead demands a meridiem or ":mm",
# so a bare count ("look at 3 apartments") is not mistaken for a clock time.
_TIME_AT_RE = re.compile(
    r"\bat\s+(?=\d{1,2}(?::\d{2}|\s*[ap]m))(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b",
    re.IGNORECASE,
)
# Bare clock times need a meridiem so digits in the task text are left alone.
_TIME_BARE_RE = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", re.IGNORECASE)

_TOMORROW_RE = re.compile(r"\btomorrow\b", re.IGNORECASE)
_TONIGHT_RE = re.compile(r"\btonight\b", re.IGNORECASE)
_TODAY_RE = re.compile(r"\btoday\b", re.IGNORECASE)
# The qualifier is captured because "next friday" is a week later than "friday".
_WEEKDAY_RE = re.compile(
    r"\b(?:(next|this|on)\s+)?(" + "|".join(_WEEKDAYS) + r")\b", re.IGNORECASE
)

_HIGH_PRIORITY_RE = re.compile(
    r"\b(?:urgent(?:ly)?|asap|critical|important)\b|!!+", re.IGNORECASE
)
_LOW_PRIORITY_RE = re.compile(
    r"\b(?:no rush|sometime|whenever|low priority)\b", re.IGNORECASE
)

_LEADING_FILLER_RE = re.compile(r"^(?:please\s+)?remind me to\s+", re.IGNORECASE)
_TRIM_CHARS = " \t-–—:;,."

# Punctuation repair for the gaps that cutting recognised phrases leaves behind.
_SPACE_BEFORE_PUNCT_RE = re.compile(r"\s+([,;:.])")
_REPEATED_COMMA_RE = re.compile(r",(?:\s*,)+")
_WORD_RE = re.compile(r"[a-z']+")
#: A trailing clause made only of these is residue, not part of the title.
_FILLER_WORDS = frozenset(
    {"a", "an", "at", "by", "for", "is", "it", "its", "on", "please", "that", "the", "this"}
)


def _take(pattern: Pattern[str], text: str) -> tuple[re.Match | None, str]:
    """Return the first match plus `text` with that match cut out."""
    match = pattern.search(text)
    if match is None:
        return None, text
    return match, f"{text[: match.start()]} {text[match.end():]}"


def _clock(match: re.Match) -> time | None:
    """Build a time from an (hour, minute, meridiem) match, or None if nonsensical."""
    hour = int(match.group(1))
    minute = int(match.group(2) or 0)
    meridiem = (match.group(3) or "").lower()
    if meridiem == "pm" and hour < 12:
        hour += 12
    elif meridiem == "am" and hour == 12:
        hour = 0
    if hour > 23 or minute > 59:
        return None
    return time(hour, minute)


def _extract_time(text: str) -> tuple[time | None, str]:
    """Pull an explicit time of day out of `text`."""
    for pattern, fixed in ((_NOON_RE, time(12, 0)), (_MIDNIGHT_RE, time(0, 0))):
        match, rest = _take(pattern, text)
        if match is not None:
            return fixed, rest
    for pattern in (_TIME_AT_RE, _TIME_BARE_RE):
        match, rest = _take(pattern, text)
        if match is not None:
            clock = _clock(match)
            if clock is not None:
                return clock, rest
    return None, text


def _weekday_date(name: str, qualifier: str | None, now: datetime) -> date:
    """The upcoming occurrence of a weekday; "next" means the one after that."""
    weekday = _WEEKDAYS[name.lower()]
    target = now + relativedelta(weekday=weekday(+1))
    if target.date() == now.date():
        target = now + relativedelta(weekday=weekday(+2))
    if (qualifier or "").lower() == "next":
        target += relativedelta(days=7)
    return target.date()


def _extract_day(text: str, now: datetime) -> tuple[date | None, time | None, str]:
    """Pull a day out of `text`, plus the time that day implies ("tonight")."""
    match, rest = _take(_TOMORROW_RE, text)
    if match is not None:
        return (now + relativedelta(days=1)).date(), None, rest

    match, rest = _take(_TONIGHT_RE, text)
    if match is not None:
        return now.date(), _EVENING, rest

    match, rest = _take(_TODAY_RE, text)
    if match is not None:
        return now.date(), None, rest

    match, rest = _take(_WEEKDAY_RE, text)
    if match is not None:
        return _weekday_date(match.group(2), match.group(1), now), None, rest

    return None, None, text


def _extract_priority(text: str) -> tuple[Priority, str]:
    match, rest = _take(_HIGH_PRIORITY_RE, text)
    if match is not None:
        return "high", rest
    match, rest = _take(_LOW_PRIORITY_RE, text)
    if match is not None:
        return "low", rest
    return "medium", text


def _drop_filler_tail(title: str) -> str:
    """Drop trailing comma clauses left as residue, such as "..., it is"."""
    while True:
        head, comma, tail = title.rpartition(",")
        words = set(_WORD_RE.findall(tail.lower()))
        if not comma or not words or not words <= _FILLER_WORDS:
            return title
        title = head


def _repair(title: str) -> str:
    """Close the punctuation gaps that cutting recognised phrases opens up."""
    title = _SPACE_BEFORE_PUNCT_RE.sub(r"\1", title)
    title = _REPEATED_COMMA_RE.sub(",", title)
    return _drop_filler_tail(title).strip(_TRIM_CHARS)


def _clean_title(remainder: str, original: str) -> str:
    """Tidy what is left after the recognised phrases were removed."""
    for candidate in (remainder, original):
        title = re.sub(r"\s+", " ", candidate).strip()
        title = _repair(_LEADING_FILLER_RE.sub("", title).strip(_TRIM_CHARS))
        if title:
            return (title[0].upper() + title[1:])[:_MAX_TITLE_LENGTH]
    return "New task"


class HeuristicTaskParser(TaskParser):
    """Rule-based parser. Always succeeds, so it can back any other parser."""

    source: ClassVar[ParserSource] = "heuristic"

    def parse(self, text: str, now: datetime) -> ParsedTask:
        explicit_time, rest = _extract_time(text)
        day, implied_time, rest = _extract_day(rest, now)
        priority, rest = _extract_priority(rest)

        due_date = None
        if day is not None or explicit_time is not None:
            clock = explicit_time or implied_time or _DEFAULT_TIME
            due_date = datetime.combine(day or now.date(), clock, tzinfo=now.tzinfo)
            if day is None and due_date < now:
                # A bare time of day means the next time that clock comes round.
                due_date += timedelta(days=1)

        return ParsedTask(
            title=_clean_title(rest, text),
            description="",
            due_date=due_date,
            priority=priority,
        )
