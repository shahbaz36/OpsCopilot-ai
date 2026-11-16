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
