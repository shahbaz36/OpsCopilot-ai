import asyncio
from typing import Optional
from google import genai
from app.core.config import settings

_client: Optional[genai.Client] = None


def get_gemini_client() -> genai.Client:
    """Returns a singleton instance of the Google GenAI Client."""
    global _client
    if _client is None:
        if not settings.GEMINI_API_KEY:
            raise ValueError(
                "GEMINI_API_KEY is not configured. Please check your .env file."
            )
        _client = genai.Client(api_key=settings.GEMINI_API_KEY)
    return _client


async def generate_content_with_retry(
    client: genai.Client, *, model: str, contents, config, max_retries: int = 2
):
    """Retries transient Gemini 503/429 responses with a short delay."""
    for attempt in range(max_retries + 1):
        try:
            return await client.aio.models.generate_content(
                model=model,
                contents=contents,
                config=config,
            )
        except Exception as e:
            err_text = str(e)
            is_transient = "503" in err_text or "429" in err_text or "UNAVAILABLE" in err_text
            if not is_transient or attempt == max_retries:
                raise
            await asyncio.sleep(2 * (attempt + 1))
