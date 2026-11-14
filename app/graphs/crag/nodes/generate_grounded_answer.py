from app.vectorstore.embedding import get_client
from google.genai import types
from app.graphs.crag.state import CRAGState
from app.graphs.crag.schemas.grounded_answer import GroundedAnswer
from app.graphs.crag.prompts.grounded_answer import (
    GROUNDED_ANSWER_SYSTEM_PROMPT,
    GROUNDED_ANSWER_USER_TEMPLATE,
)

def format_context_for_prompt(docs: list[dict]) -> str:
    """Formats relevant document chunks into numbered reference blocks for the LLM."""
    if not docs:
        return "No relevant documents found."
    
    context_blocks = []
    for i, doc in enumerate(docs, start=1):
        block = (
            f"[Ref-{i}] File: {doc.get('file_name', 'Unknown')} (Page {doc.get('page_number', 'N/A')})\n"
            f"Content: \"\"\"\n{doc.get('text', '').strip()}\n\"\"\""
        )
        context_blocks.append(block)
        
    return "\n\n".join(context_blocks)

    
def generate_grounded_answer(state: CRAGState) -> dict:
    """Node: Synthesizes a factual answer with [Ref-N] citations based on relevant_documents."""
    relevant_docs = state.get("relevant_documents", [])
    
    # 1. If no relevant docs exist after grading/retries, fallback immediately
    if not relevant_docs:
        return {
            "generated_answer": "Based on available company documents, this policy cannot be confirmed.",
            "citations": []
        }

    # 2. Format context with [Ref-1], [Ref-2] tags
    formatted_context = format_context_for_prompt(relevant_docs)
    
    user_prompt = GROUNDED_ANSWER_USER_TEMPLATE.format(
        user_query=state["user_query"],
        formatted_context=formatted_context
    )

    client = get_client()

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=GROUNDED_ANSWER_SYSTEM_PROMPT,
            response_mime_type="application/json",
            response_schema=GroundedAnswer,
            temperature=0.2, # Low temperature for factual synthesis
        ),
    )

    result = GroundedAnswer.model_validate_json(response.text)
    return {
        "generated_answer": result.answer,
    }