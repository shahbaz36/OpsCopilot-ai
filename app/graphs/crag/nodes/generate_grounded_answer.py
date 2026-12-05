import logging
from typing import List, Dict, Any
from google.genai import types

from app.core.config import settings
from app.core.gemini import generate_content_with_retry, get_gemini_client
from app.graphs.crag.prompts.grounded_answer import (
    GROUNDED_ANSWER_SYSTEM_PROMPT,
    GROUNDED_ANSWER_USER_TEMPLATE,
)
from app.graphs.crag.schemas.grounded_answer import GroundedAnswer
from app.graphs.crag.state import CRAGState

logger = logging.getLogger("opscopilot.ai.crag.generate")

FALLBACK_ANSWER = "Based on available company documents, this policy cannot be confirmed."


def format_context_for_prompt(docs: List[Dict[str, Any]]) -> str:
    """Formats relevant document chunks into numbered reference blocks for the LLM."""
    if not docs:
        return "No relevant documents found."

    context_blocks = []
    for i, doc in enumerate(docs, start=1):
        text_content = (doc.get("text") or "").strip()
        block = (
            f"[Ref-{i}] File: {doc.get('file_name', 'Unknown')} (Page {doc.get('page_number', 'N/A')})\n"
            f'Content: """\n{text_content}\n"""'
        )
        context_blocks.append(block)

    return "\n\n".join(context_blocks)


async def generate_grounded_answer(state: CRAGState) -> dict:
    """Node: Synthesizes a factual answer with [Ref-N] citations based on relevant_documents."""
    relevant_docs = state.get("relevant_documents") or []
    user_query = state.get("user_query", "")

    # 1. If no relevant docs exist after grading/retries, fallback immediately
    if not relevant_docs:
        return {
            "generated_answer": FALLBACK_ANSWER,
            "citations": [],
        }

    # 2. Format context with [Ref-1], [Ref-2] tags
    formatted_context = format_context_for_prompt(relevant_docs)

    user_prompt = GROUNDED_ANSWER_USER_TEMPLATE.format(
        user_query=user_query,
        formatted_context=formatted_context,
    )

    client = get_gemini_client()

    try:
        response = await generate_content_with_retry(
            client,
            model=settings.LLM_MODEL,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=GROUNDED_ANSWER_SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=GroundedAnswer,
                temperature=0.2,  # factual synthesis
            ),
        )
        result = GroundedAnswer.model_validate_json(response.text)
        answer = result.answer if result.has_sufficient_context else FALLBACK_ANSWER
    except Exception as e:
        logger.error(f"Grounded answer generation failed: {e}")
        answer = FALLBACK_ANSWER

    return {
        "generated_answer": answer,
    }
