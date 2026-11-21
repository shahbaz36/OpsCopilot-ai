import logging
from app.core.gemini import get_gemini_client
from app.core.config import settings
from google.genai import types

from app.graphs.triage.state import TriageState
from app.graphs.crag.state import CRAGState
from app.schemas.readPolicy import ReadRequest
from app.services.crag_services import run_crag_pipeline

from app.graphs.triage.prompts.evaluate_policy import (
    EVALUATE_POLICY_SYSTEM_PROMPT,
    EVALUATE_POLICY_USER_TEMPLATE,
)
from app.graphs.triage.schemas.evaluate_policy import PolicyComplianceResult

logger = logging.getLogger("opscopilot.ai.api.triage.eval_policy")


async def evaluate_policy(state: TriageState) -> dict:
    """Evaluates the request on the basis of organization policy. CRAG is used to fetch relevant policy sections."""
    try:
        # CRAG: Generate answer and Citation
        email_summary = state.get("issue_summary")
        plan = state.get("extracted_plan") or "Unknown"

        crag_query = f"Under company policy, is the customer eligible for this: {email_summary}? Plan: {plan}"
        workspace_id = state.get("workspace_id")

        crag_response = await run_crag_pipeline(
            ReadRequest(query=crag_query, workspace_id=workspace_id)
        )

        crag_answer = crag_response.answer or "No answer generated."
        citations = crag_response.citations or []
        crag_citations = (
            "\n\n".join(
                [
                    f"[{c.ref_tag}] {c.file_name} (Page {c.page_number}): {c.snippet}"
                    for c in citations
                ]
            )
            or []
        )

        if not citations and crag_response.retrieval_quality == "empty":
            return {
                "policy_determination": "escalation_required",
                "policy_evidence": [],
            }

        # Evaluation based on retrieved policy
        ticket_cat = state.get("ticket_category")
        priority = state.get("priority")
        issue_summary = state.get("issue_summary")

        prompt = EVALUATE_POLICY_USER_TEMPLATE.format(
            ticket_category=ticket_cat,
            priority=priority,
            extracted_plan=plan,
            issue_summary=issue_summary,
            crag_answer=crag_answer,
            citations_text=crag_citations,
        )

        client = get_gemini_client()

        response = await client.aio.models.generate_content(
            model=settings.LLM_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=EVALUATE_POLICY_SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=PolicyComplianceResult,
                temperature=0.0,
            ),
        )

        result = PolicyComplianceResult.model_validate_json(response.text)

        policy_evidence = [
            c.model_dump() if hasattr(c, "model_dump") else dict(c) for c in citations
        ]

        return {
            "policy_determination": result.determination,
            "policy_evidence": policy_evidence,
        }

    except Exception as e:
        logger.error(f"Policy evaluation failed: {e}")
        return {
            "policy_determination": "escalation_required",
            "policy_evidence": [],
        }
