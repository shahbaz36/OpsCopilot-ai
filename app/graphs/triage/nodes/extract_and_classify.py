import logging
from app.graphs.triage.state import TriageState
from app.graphs.triage.prompts.extract_and_classify import (
    CLASSIFY_AND_EXTRACT_SYSTEM_PROMPT,
    CLASSIFY_AND_EXTRACT_USER_TEMPLATE,
)
from app.graphs.triage.schemas.extract_and_classify import TicketClassificationResult
from app.core.gemini import generate_content_with_retry, get_gemini_client
from app.core.config import settings
from google.genai import types

logger = logging.getLogger("opscopilot.ai.api.triage.extract_and_classify")


async def extract_and_classify(state: TriageState) -> dict:
    """Extract metadata from the raw_email and classify the ticket category and priority"""
    raw_email = state.get("raw_email")
    customer_name = state.get("customer_name") or ""
    customer_email = state.get("customer_email") or ""
    prompt = CLASSIFY_AND_EXTRACT_USER_TEMPLATE.format(
        raw_email=raw_email,
        customer_name=customer_name,
        customer_email=customer_email,
    )
    try:
        client = get_gemini_client()
        response = await generate_content_with_retry(
            client,
            model=settings.LLM_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=CLASSIFY_AND_EXTRACT_SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=TicketClassificationResult,
                temperature=0.2,
            ),
        )

        result = TicketClassificationResult.model_validate_json(response.text)
        return {
            "ticket_category": result.ticket_category,
            "priority": result.priority,
            "issue_summary": result.issue_summary,
            "extracted_plan": result.extracted_plan,
            "customer_name": state.get("customer_name") or result.customer_name,
            "customer_email": state.get("customer_email") or result.customer_email,
        }
    except Exception as e:
        logger.error(f"failed to extract and classify the ticket: {e}")
        return {
            "ticket_category": "general",
            "priority": "medium",
            "issue_summary": raw_email[:200],
        }
