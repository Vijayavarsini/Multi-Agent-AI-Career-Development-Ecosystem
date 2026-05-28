"""
Debug API routes for diagnostics (no secrets returned).
"""
import logging
from fastapi import APIRouter, Query

from core.config import settings
from services.llm_service import chat_completion

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/groq")
async def groq_debug(run_test: bool = Query(False)):
    """Return Groq config health and optionally run a small test call."""
    api_key = settings.GROQ_API or ""
    info = {
        "api_key_set": bool(api_key),
        "api_key_len": len(api_key),
        "model": settings.GROQ_MODEL,
        "base_url": "https://api.groq.com/openai/v1",
    }

    if not run_test:
        return info

    try:
        content = await chat_completion(
            messages=[
                {"role": "system", "content": "Return the word OK."},
                {"role": "user", "content": "Ping"},
            ],
            temperature=0.0,
            max_tokens=5,
            provider="groq",
        )
        info["test_ok"] = True
        info["test_response"] = (content or "").strip()[:20]
    except Exception as e:
        logger.warning(f"Groq test failed: {e}")
        info["test_ok"] = False
        info["test_error"] = str(e)[:200]

    return info
