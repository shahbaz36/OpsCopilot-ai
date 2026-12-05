import logging
import uuid
from langgraph.types import Command

from app.graphs.triage.graph import get_triage_graph
from app.graphs.triage.state import TriageState
from app.schemas.triage import (
    TriageRequest,
    TriageResponse,
    TriageResumeRequest,
    TriageResumeResponse,
)

logger = logging.getLogger("opscopilot.ai.services.triage")

triage_graph = None


def _resolve_triage_graph():
    return triage_graph if triage_graph is not None else get_triage_graph()


class WorkflowThreadNotFoundError(Exception):
    """Raised when the requested triage checkpoint thread does not exist."""


class WorkspaceMismatchError(Exception):
    """Raised when a workspace attempts to resume a thread owned by another workspace."""


class WorkflowNotPausedError(Exception):
    """Raised when attempting to resume a triage thread that is not awaiting review."""


async def initiate_triage(payload: TriageRequest) -> TriageResponse:
    logger.info(f"Initiating triage for workspace: {payload.workspace_id}")
    initial_state: TriageState = {
        "workspace_id": payload.workspace_id,
        "raw_email": payload.raw_email,
        "customer_name": payload.customer_name,
        "customer_email": payload.customer_email,
        "ticket_id": payload.ticket_id,
    }

    ticket_ref = payload.ticket_id or uuid.uuid4().hex[:12]
    thread_id = f"thread_{payload.workspace_id}_{ticket_ref}"

    config = {"configurable": {"thread_id": thread_id}}

    # Invoke graph
    result = await _resolve_triage_graph().ainvoke(initial_state, config=config)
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
    logger.info(
        f"Resuming triage for workspace: {payload.workspace_id}, thread: {payload.thread_id} with action: {payload.action}"
    )
    config = {"configurable": {"thread_id": payload.thread_id}}

    snapshot = await _resolve_triage_graph().aget_state(config)
    if not snapshot or (snapshot.created_at is None and not snapshot.values):
        raise WorkflowThreadNotFoundError(
            f"Workflow thread '{payload.thread_id}' not found."
        )

    values = snapshot.values if isinstance(snapshot.values, dict) else {}
    state_workspace_id = values.get("workspace_id")
    if state_workspace_id is not None:
        if str(state_workspace_id) != payload.workspace_id:
            raise WorkspaceMismatchError(
                "Workspace does not match this triage workflow thread."
            )
    elif not payload.thread_id.startswith(f"thread_{payload.workspace_id}_"):
        raise WorkspaceMismatchError(
            "Workspace does not match this triage workflow thread."
        )

    has_interrupt = bool(getattr(snapshot, "interrupts", None))
    if not snapshot.next and not has_interrupt:
        raise WorkflowNotPausedError(
            "Workflow thread is not currently awaiting human review."
        )

    resume_command = Command(
        resume={
            "action": payload.action,
            "edited_response": payload.edited_response,
            "reviewer_id": payload.reviewer_id,
        }
    )

    final_state = await _resolve_triage_graph().ainvoke(resume_command, config=config)

    return TriageResumeResponse(
        status="completed" if payload.action == "approve" else "rejected",
        thread_id=payload.thread_id,
        execution_result=final_state.get("execution_result", "completed"),
        final_response=final_state.get("draft_response"),
    )
