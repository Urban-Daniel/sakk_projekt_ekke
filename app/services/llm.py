"""Vékony Anthropic-kliens. Ha nincs API-kulcs, a hívók sablonos tartalékszöveget használnak."""
import logging

from ..config import settings

log = logging.getLogger(__name__)


class LLMUnavailable(Exception):
    pass


async def complete(system: str, user: str, max_tokens: int = 700) -> str:
    if not settings.anthropic_api_key:
        raise LLMUnavailable("Nincs ANTHROPIC_API_KEY beállítva.")
    from anthropic import AsyncAnthropic

    client = AsyncAnthropic(api_key=settings.anthropic_api_key)
    try:
        msg = await client.messages.create(model=settings.llm_model, max_tokens=max_tokens,
                                           system=system, messages=[{"role": "user", "content": user}])
    except Exception as exc:
        log.warning("LLM-hiba: %s", type(exc).__name__)
        raise LLMUnavailable(str(exc)) from exc
    return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text").strip()
