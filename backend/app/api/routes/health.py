"""Liveness endpoint, also used by the frontend to decide what to tell the user."""

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings

router = APIRouter(tags=["health"])


@router.get("/health")
def health(settings: Settings = Depends(get_settings)) -> dict[str, object]:
    """Report readiness and whether the LLM parser is configured (never the key)."""
    return {"status": "ok", "llm_configured": settings.llm_configured}
