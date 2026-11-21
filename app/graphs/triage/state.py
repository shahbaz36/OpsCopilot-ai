from typing import TypedDict, Any, Dict, List, Optional, Literal


class TriageState(TypedDict, total=False):
    # Incoming
    workspace_id: str
    ticket_id: Optional[str]
    raw_email: str
    customer_email: Optional[str]
    customer_name: Optional[str]

    # Triage: classification_node
    ticket_category: Literal["billing", "technical", "account", "general"]
    priority: Literal["low", "medium", "high", "urgent"]
    issue_summary: str
    extracted_plan: Optional[str]

    # Triage: Crag and eval by policy_node
    policy_evidence: List[Dict[str, Any]]
    policy_determination: Literal["eligible", "ineligible", "escalation_required"]

    # Generated response & HITL
    draft_response: str
    human_decision: Optional[Dict[str, Any]]
    execution_result: Optional[str]
