"""Natural-language parsing endpoint."""

from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends

from app.api.deps import Clock, get_now, get_task_parser
from app.schemas.task import ParseRequest, ParseResult
from app.services.parsing.fallback import FallbackTaskParser

router = APIRouter(prefix="/tasks", tags=["tasks"])


def _resolve_zone(name: str | None) -> ZoneInfo | None:
    """Look up an IANA zone name, ignoring one that is unknown or malformed."""
    if not name:
        return None
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        return None


@router.post("/parse", response_model=ParseResult)
def parse_task(
    payload: ParseRequest,
    parser: FallbackTaskParser = Depends(get_task_parser),
    now: Clock = Depends(get_now),
) -> ParseResult:
    """Preview the task a sentence describes.

    Parsing only - the client shows the result and decides whether to create it,
    which keeps a human in the loop for anything the model got wrong.
    """
    # The client's zone when it sent a usable one, else the server's local time,
    # so relative dates resolve the way the user means.
    return parser.parse(payload.text, now(_resolve_zone(payload.timezone)))
