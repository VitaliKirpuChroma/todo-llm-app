"""Natural-language parsing endpoint."""

from datetime import datetime

from fastapi import APIRouter, Depends

from app.api.deps import get_task_parser
from app.schemas.task import ParseRequest, ParseResult
from app.services.parsing.fallback import FallbackTaskParser

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("/parse", response_model=ParseResult)
def parse_task(
    payload: ParseRequest,
    parser: FallbackTaskParser = Depends(get_task_parser),
) -> ParseResult:
    """Preview the task a sentence describes.

    Parsing only - the client shows the result and decides whether to create it,
    which keeps a human in the loop for anything the model got wrong.
    """
    # Local time with an offset, so relative dates resolve the way the user means.
    return parser.parse(payload.text, datetime.now().astimezone())
