import logging
from app.graphs.triage.state import TriageState

logger = logging.getLogger("opscopilot.ai.triage.finalize_action")

def finalize_action(state: TriageState) -> dict:
    """Processes the human reviewer's decision after resumption."""
    human_decision = state.get("human_decision") or {}
    action = human_decision.get("action", "approve")
    edited_response = human_decision.get("edited_response")

    if action == "approve":
        final_text = edited_response if edited_response else state.get("draft_response", "")
        logger.info("Human approved the action. Simulate email dispatch.")
        return {
            "draft_response": final_text,
            "execution_result": "dispatched",
        }
    else:
        logger.info("Human rejected the action.")
        return {
            "execution_result": "rejected",
        }