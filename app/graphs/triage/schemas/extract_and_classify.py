from typing import Literal, Optional
from pydantic import BaseModel, Field


class TicketClassificationResult(BaseModel):
    """Schema for extracting ticket metadata and classification from incoming customer email."""

    ticket_category: Literal["billing", "technical", "account", "general"] = Field(
        description="The primary domain: 'billing', 'technical', 'account', or 'general'."
    )
    priority: Literal["low", "medium", "high", "urgent"] = Field(
        description="Operational urgency: 'low', 'medium', 'high', or 'urgent'."
    )
    issue_summary: str = Field(
        description="A concise 1-2 sentence summary of the problem and explicit request, formatted to search company policy documents."
    )
    customer_name: Optional[str] = Field(
        default=None,
        description="Full name of the customer if found in greeting, body, or signature; otherwise null.",
    )
    customer_email: Optional[str] = Field(
        default=None,
        description="Customer email address if found in the email text or signature; otherwise null.",
    )
    extracted_plan: Optional[str] = Field(
        default=None,
        description="Subscription tier mentioned (e.g. 'Annual Pro', 'Enterprise', 'Starter'); otherwise null.",
    )

