import logging
from typing import List, Dict, Any
from google.genai import types

from app.core.config import settings
from app.core.gemini import generate_content_with_retry, get_gemini_client
from app.graphs.crag.prompts.grading import (
    BATCH_GRADE_DOCUMENTS_USER_TEMPLATE,
    GRADE_DOCUMENTS_SYSTEM_PROMPT,
    GRADE_DOCUMENTS_USER_TEMPLATE,
)
from app.graphs.crag.schemas.grading import BatchGradeResult, GradeResult
from app.graphs.crag.state import CRAGState

logger = logging.getLogger("opscopilot.ai.crag.grade")


async def grade_one_chunk(client, query: str, chunk: Dict[str, Any]) -> GradeResult:
    """Helper function to evaluate relevance of a single chunk using Gemini."""
    prompt = GRADE_DOCUMENTS_USER_TEMPLATE.format(
        query=query,
        file_name=chunk.get("file_name", "Unknown"),
        page_number=chunk.get("page_number", "N/A"),
        chunk_index=chunk.get("chunk_index", 0),
        text=chunk.get("text", ""),
    )

    try:
        response = await generate_content_with_retry(
            client,
            model=settings.FAST_LLM_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=GRADE_DOCUMENTS_SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=GradeResult,
                temperature=0.0,
            ),
        )
        return GradeResult.model_validate_json(response.text)
    except Exception as e:
        logger.warning(f"Grading failed for chunk {chunk.get('chunk_index')}: {e}")
        return GradeResult(
            reasoning=f"Grading error: {str(e)}",
            is_relevant=False,
            score=0.0,
        )


def _chunk_key(chunk: Dict[str, Any]) -> tuple:
    return (
        chunk.get("file_name"),
        chunk.get("page_number"),
        chunk.get("chunk_index"),
        (chunk.get("text") or "")[:50],
    )


async def grade_chunks_batch(
    client, query: str, chunks: List[Dict[str, Any]]
) -> List[GradeResult]:
    """Evaluates all retrieved chunks in one Gemini request to avoid per-chunk rate limits."""
    blocks = []
    for idx, chunk in enumerate(chunks):
        blocks.append(
            f"[{idx}] File: {chunk.get('file_name', 'Unknown')} | "
            f"Page: {chunk.get('page_number', 'N/A')} | "
            f"Chunk: {chunk.get('chunk_index', 0)}\n"
            f"\"\"\"\n{chunk.get('text', '')}\n\"\"\""
        )

    prompt = BATCH_GRADE_DOCUMENTS_USER_TEMPLATE.format(
        query=query,
        chunks_block="\n\n".join(blocks),
    )

    try:
        response = await generate_content_with_retry(
            client,
            model=settings.FAST_LLM_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=GRADE_DOCUMENTS_SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=BatchGradeResult,
                temperature=0.0,
            ),
        )
        parsed = BatchGradeResult.model_validate_json(response.text)
        by_num = {item.chunk_num: item for item in parsed.grades}
        results = []
        for idx in range(len(chunks)):
            item = by_num.get(idx)
            if item:
                results.append(
                    GradeResult(
                        reasoning=item.reasoning,
                        is_relevant=item.is_relevant,
                        score=item.score,
                    )
                )
            else:
                results.append(GradeResult(reasoning="Missing grade", is_relevant=False, score=0.0))
        return results
    except Exception as e:
        logger.warning(f"Batch grading failed: {e}")
        return [
            GradeResult(reasoning=f"Grading error: {str(e)}", is_relevant=False, score=0.0)
            for _ in chunks
        ]


async def grade_documents(state: CRAGState) -> dict:
    """
    Evaluates retrieved chunks in a single Gemini call.
    Accumulates and deduplicates relevant documents across retries to prevent context loss.
    """
    retrieved_docs = state.get("retrieved_documents") or []
    user_query = state.get("user_query", "")
    existing_relevant = state.get("relevant_documents") or []

    client = get_gemini_client()

    if retrieved_docs:
        grades = await grade_chunks_batch(client, user_query, retrieved_docs)
    else:
        grades = []

    # Preserve and deduplicate relevant documents across retries
    seen_keys = {_chunk_key(doc) for doc in existing_relevant}
    accumulated_relevant = list(existing_relevant)
    new_scores = []

    for chunk, grade in zip(retrieved_docs, grades):
        if grade.is_relevant and grade.score >= 0.70:
            key = _chunk_key(chunk)
            if key not in seen_keys:
                seen_keys.add(key)
                accumulated_relevant.append(chunk)
            new_scores.append(grade.score)

    # Determine retrieval quality based on total accumulated relevant evidence
    if len(accumulated_relevant) >= 2:
        retrieval_quality = "sufficient"
    elif len(accumulated_relevant) == 1:
        avg_score = (sum(new_scores) / len(new_scores)) if new_scores else 0.80
        retrieval_quality = "sufficient" if avg_score >= 0.85 else "insufficient"
    else:
        retrieval_quality = (
            "insufficient" if (retrieved_docs or existing_relevant) else "empty"
        )

    return {
        "relevant_documents": accumulated_relevant,
        "retrieval_quality": retrieval_quality,
    }
