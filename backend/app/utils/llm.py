"""
LLM utility – uses Groq API with Llama 3.3 70B model.
Provides a single `call_llm` coroutine used by every agent.
"""
import os
from dotenv import load_dotenv
from groq import AsyncGroq

load_dotenv()

_client = AsyncGroq(api_key=os.getenv("GROQ_API_KEY"))
_MODEL = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")
_STRICT_ERRORS = os.getenv("LLM_STRICT_ERRORS", "0").strip().lower() in {"1", "true", "yes", "on"}


async def call_llm(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.7,
    max_tokens: int = 2048,
    response_format: dict | None = None,
) -> str:
    """Send a chat completion request to Groq and return the assistant message text."""
    # When no key is present (or intentionally disabled), return a safe fallback response
    # so the workflow can continue with heuristic/default logic in agents.
    if not os.getenv("GROQ_API_KEY", "").strip():
        if response_format and response_format.get("type") == "json_object":
            return "{}"
        return "LLM unavailable."

    kwargs: dict = {
        "model": _MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if response_format:
        kwargs["response_format"] = response_format

    try:
        response = await _client.chat.completions.create(**kwargs)
        return response.choices[0].message.content or ""
    except Exception as exc:
        if _STRICT_ERRORS:
            raise

        # Graceful degradation for transient/API limit failures.
        print(f"[LLM] Warning: {type(exc).__name__}: {str(exc)[:220]}")

        if response_format and response_format.get("type") == "json_object":
            return "{}"
        return "LLM temporarily unavailable."
