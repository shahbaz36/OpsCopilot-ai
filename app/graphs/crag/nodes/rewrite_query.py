import logging
from google.genai import types

from app.core.config import settings
from app.core.gemini import generate_content_with_retry, get_gemini_client
from app.graphs.crag.prompts.rewrite import (
    REWRITE_QUERY_SYSTEM_PROMPT,
    REWRITE_QUERY_USER_TEMPLATE,
)
from app.graphs.crag.schemas.rewrite import QueryRewrite
from app.graphs.crag.state import CRAGState

logger = logging.getLogger("opscopilot.ai.crag.rewrite")


async def rewrite_query(state: CRAGState) -> dict:
    """Node: Rewrites the search query to improve retrieval and increments retry count."""
    client = get_gemini_client()

    user_query = state.get("user_query", "")
    current_search_query = state.get("current_search_query") or user_query
    current_retry = state.get("retry_count", 0)

    prompt = REWRITE_QUERY_USER_TEMPLATE.format(
        user_query=user_query,
        current_search_query=current_search_query,
    )

    try:
        response = await generate_content_with_retry(
            client,
            model=settings.FAST_LLM_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=REWRITE_QUERY_SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=QueryRewrite,
                temperature=0.0,
            ),
        )
        rewrite_result = QueryRewrite.model_validate_json(response.text)
        improved_query = rewrite_result.improved_query
    except Exception as e:
        logger.warning(f"Query rewrite failed: {e}. Retaining current search query.")
        improved_query = current_search_query

    return {
        "current_search_query": improved_query,
        "retry_count": current_retry + 1,
    }
