from typing import Optional, Literal, List

from pydantic import BaseModel, Field


class TriageRequest(BaseModel):
    workspace_id: str
    raw_email: str
    customer_name: Optional[str] = None
    customer_email: Optional[str] = None
    ticket_id: Optional[str] = None


class PolicyEvidenceItem(BaseModel):
    """Citation items formatted for the frontend Review."""

    ref_tag: str
    file_name: str
    page_number: Optional[int] = None
    chunk_index: Optional[int] = None
    snippet: str


class TriageResponse(BaseModel):
    """Returned to Express when the graph pauses at human_review_interrupt."""

    status: Literal["paused_for_review", "completed"] = "paused_for_review"
    thread_id: str = Field(
        description="Unique LangGraph thread ID used to resume this execution"
    )
    ticket_category: str
    priority: str
    issue_summary: str
    extracted_plan: Optional[str] = None
    customer_name: Optional[str] = None
    customer_email: Optional[str] = None
    # (displayed in React UI)
    policy_determination: Optional[str] = None
    policy_evidence: List[PolicyEvidenceItem] = Field(default_factory=list)
    draft_response: Optional[str] = None

# Models to validate graph resumption
class TriageResumeRequest(BaseModel):
    """Payload sent when human clicks 'Approve & Dispatch' or 'Reject'."""

    thread_id: str
    action: Literal["approve", "reject"]
    edited_response: Optional[str] = None
    reviewer_id: Optional[str] = None


class TriageResumeResponse(BaseModel):
    """Returned after graph resumes and runs finalize_action to completion."""

    status: Literal["completed", "rejected"]
    thread_id: str
    execution_result: str  
    final_response: Optional[str] = None
    exectution_result: str
