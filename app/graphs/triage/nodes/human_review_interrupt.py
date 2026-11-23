import logging
from langgraph.types import interrupt
from app.graphs.triage.state import TriageState

logger = logging.getLogger("opscopilot.ai.triage.human_review")

def human_review_interrupt(state: TriageState):
    """Pauses graph using interrupt() and waits for human reviewer decision."""
    logger.info("Triggering interrupt. Graph paused for approval")

    review_payload = {
        "ticket_category": state.get("ticket_category"),
        "priority": state.get("priority"),
        "issue_summary": state.get("issue_summary"),
        "customer_name": state.get("customer_name"),
        "customer_email": state.get("customer_email"),
        "extracted_plan": state.get("extracted_plan"),
        "policy_determination": state.get("policy_determination"),
        "policy_evidence": state.get("policy_evidence"),
        "draft_response": state.get("draft_response"),
    }
    
    human_decision = interrupt(review_payload)

    return {
        "human_decision": human_decision,
    }
