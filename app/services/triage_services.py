import logging
from langgraph.types import Command

from app.graphs.triage.graph import triage_graph
from app.graphs.triage.state import TriageState
from app.schemas.triage import (
    TriageRequest,
    TriageResponse,
    TriageResumeRequest,
    TriageResumeResponse,
)

logger = logging.getLogger("opscopilot.ai.services.triage")


async def initiate_triage(payload: TriageRequest) -> TriageResponse:
    logger.info(f"Initiating triage for workspace: {payload.workspace_id}")
    initial_state: TriageState = {
        "workspace_id": payload.workspace_id,
        "raw_email": payload.raw_email,
        "customer_name": payload.customer_name,
        "customer_email": payload.customer_email,
        "ticket_id": payload.ticket_id,
    }

    ticket_ref = payload.ticket_id or "new"
    thread_id = f"thread_{payload.workspace_id}_{ticket_ref}"

    config = {"configurable": {"thread_id": thread_id}}

    # Invoke graph
    result = await triage_graph.ainvoke(initial_state, config=config)
    is_paused = bool(result.get("__interrupt__"))

    return TriageResponse(
        status="paused_for_review" if is_paused else "completed",
        thread_id=thread_id,
        ticket_category=result.get("ticket_category") or "general",
        priority=result.get("priority") or "medium",
        issue_summary=result.get("issue_summary") or "",
        extracted_plan=result.get("extracted_plan"),
        customer_name=result.get("customer_name"),
        customer_email=result.get("customer_email"),
        policy_determination=result.get("policy_determination"),
        policy_evidence=result.get("policy_evidence") or [],
        draft_response=result.get("draft_response"),
    )


async def resume_triage(payload: TriageResumeRequest) -> TriageResumeResponse:
    logger.info(f"Resuming triage for thread: {payload.thread_id} with action: {payload.action}")
    config = {"configurable": {"thread_id": payload.thread_id}}
    resume_command = Command(
        resume={
            "action": payload.action,
            "edited_response": payload.edited_response,
            "reviewer_id": payload.reviewer_id,
        }
    )

    final_state = await triage_graph.ainvoke(resume_command, config=config)

    return TriageResumeResponse(
        status="completed" if payload.action == "approve" else "rejected",
        thread_id=payload.thread_id,
        execution_result=final_state.get("execution_result", "completed"),
        final_response=final_state.get("draft_response"),
    )

