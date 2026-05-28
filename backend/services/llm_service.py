"""
LLM Service - wraps OpenAI-compatible API calls
Raises exceptions clearly so callers can fall back gracefully.
"""
import json
import logging
from typing import Any, Dict, List, Optional

from openai import AsyncOpenAI
from core.config import settings

logger = logging.getLogger(__name__)

_client_openai: Optional[AsyncOpenAI] = None
_client_groq: Optional[AsyncOpenAI] = None


def get_llm_client(provider: str = "openai") -> AsyncOpenAI:
    global _client_openai, _client_groq
    provider = (provider or "openai").lower()

    if provider == "groq":
        if not settings.GROQ_API:
            raise ValueError("GROQ_API is not set in .env")
        if _client_groq is None:
            _client_groq = AsyncOpenAI(
                api_key=settings.GROQ_API,
                base_url="https://api.groq.com/openai/v1",
            )
        return _client_groq

    if not settings.OPENAI_API_KEY or settings.OPENAI_API_KEY.startswith("sk-your"):
        raise ValueError("OPENAI_API_KEY is not set in .env")
    if _client_openai is None:
        _client_openai = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    return _client_openai


async def chat_completion(
    messages: List[Dict[str, str]],
    model: Optional[str] = None,
    temperature: float = 0.7,
    max_tokens: int = 2000,
    response_format: Optional[Dict] = None,
    provider: str = "openai",
) -> str:
    """Call an LLM provider and return content string. Raises on failure."""
    client = get_llm_client(provider)
    if model is None:
        model = settings.GROQ_MODEL if provider.lower() == "groq" else settings.OPENAI_MODEL

    kwargs: Dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if response_format:
        kwargs["response_format"] = response_format

    try:
        response = await client.chat.completions.create(**kwargs)
        return response.choices[0].message.content or ""
    except Exception as e:
        logger.error(f"LLM call failed: {e}")
        raise  # Let callers handle it and use their fallback


async def chat_completion_json(
    messages: List[Dict[str, str]],
    model: Optional[str] = None,
    temperature: float = 0.3,
    provider: str = "openai",
) -> Dict:
    """Call LLM and parse JSON. Raises on failure."""
    content = await chat_completion(
        messages=messages,
        model=model,
        temperature=temperature,
        response_format={"type": "json_object"},
        provider=provider,
    )
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        # Strip markdown fences if present
        content = content.strip()
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        try:
            return json.loads(content.strip())
        except Exception:
            logger.error(f"Failed to parse JSON from LLM: {content[:200]}")
            raise ValueError(f"LLM returned non-JSON: {content[:100]}")


async def simple_prompt(
    prompt: str,
    system: str = "",
    temperature: float = 0.7,
    provider: str = "openai",
) -> str:
    """Simple single-turn prompt"""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    return await chat_completion(messages=messages, temperature=temperature, provider=provider)
