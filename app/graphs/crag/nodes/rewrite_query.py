from app.graphs.crag.prompts.rewrite import (REWRITE_QUERY_SYSTEM_PROMPT,
    REWRITE_QUERY_USER_TEMPLATE)
from app.graphs.crag.schemas.rewrite import QueryRewrite
from app.graphs.crag.state import CRAGState
from app.vectorstore.embedding import get_client
from google.genai import types

def rewrite_query(state: CRAGState) -> dict: 
    """Node: Rewrites the search query to improve retrieval and increments retry count."""
    client = get_client()

    prompt = REWRITE_QUERY_USER_TEMPLATE.format(
        user_query = state['user_query'],
        current_search_query = state.get("current_search_query", state["user_query"])
    )

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=REWRITE_QUERY_SYSTEM_PROMPT,
            response_mime_type="application/json",
            response_schema=QueryRewrite,
            temperature=0.0,
        ),
    )

    rewrite_result = QueryRewrite.model_validate_json(response.text)
    
    current_retry = state.get("retry_count", 0)

    return {
        "current_search_query": rewrite_result.improved_query,
        "retry_count": current_retry + 1,
    }
    
