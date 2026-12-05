import logging
from app.core.gemini import generate_content_with_retry, get_gemini_client
from app.core.config import settings
from google.genai import types

from app.graphs.triage.state import TriageState
from app.graphs.triage.prompts.draft_response import (
    DRAFT_RESPONSE_SYSTEM_PROMPT,
    DRAFT_RESPONSE_USER_TEMPLATE,
)
from app.graphs.triage.schemas.draft_response import DraftResponseResult

logger = logging.getLogger("opscopilot.ai.api.triage.draft_response")


async def draft_response(state: TriageState):
    """Node: Draft a response for email query based on policy evidences"""
    try:
        customer_name = state.get("customer_name") or "Valued Customer"
        customer_email = state.get("customer_email", "")
        subscription_plan = state.get("extracted_plan")
        category = state.get("ticket_category")
        priority = state.get("priority")
        issue_summary = state.get("issue_summary")
        raw_email = state.get("raw_email")
        policy_determination = state.get("policy_determination")
        policy_evidence = state.get("policy_evidence")

        if policy_evidence:
            evidence_lines = []
            for item in policy_evidence:
                ref_tag = item.get("ref_tag", "[Ref]")
                file_name = item.get("file_name", "Policy Document")
                page = item.get("page_number", "N/A")
                snippet = item.get("snippet", "")
                evidence_lines.append(
                    f'{ref_tag} {file_name} (Page {page}):\n"{snippet}"'
                )
            policy_evidence_text = "\n\n".join(evidence_lines)
        else:
            policy_evidence_text = (
                "No specific policy citations available. Treat with standard protocol."
            )

        prompt = DRAFT_RESPONSE_USER_TEMPLATE.format(
            customer_name=customer_name,
            customer_email=customer_email,
            extracted_plan=subscription_plan,
            ticket_category=category,
            priority=priority,
            issue_summary=issue_summary,
            raw_email=raw_email,
            policy_determination=policy_determination,
            policy_evidence_text=policy_evidence_text,
        )

        client = get_gemini_client()

        response = await generate_content_with_retry(
            client,
            model=settings.LLM_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=DRAFT_RESPONSE_SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=DraftResponseResult,
                temperature=0.3,
            ),
        )
        result = DraftResponseResult.model_validate_json(response.text)

        return {"draft_response": result.draft_response}

    except Exception as e:
        logger.error(f"failed to draft a response: {e}", exc_info=True)

        fallback_draft = (
            f"Dear {customer_name},\n\n"
            "Thank you for contacting our support team. We have received your request regarding your "
            f"{subscription_plan} subscription and are currently reviewing the details.\n\n"
            "A member of our team will follow up with you shortly.\n\n"
            "Best regards,\nSupport Operations Team"
        )
        return {
            "draft_response": fallback_draft,
        }
