from pydantic import BaseModel, Field
from typing import List

class QueryRewrite(BaseModel):
    """Structured output schema for reforming a user query for vector retrieval."""
    
    reasoning: str = Field(
        description="A brief 1-sentence explanation of why the query was rewritten and what domain terms or policy concepts were emphasized."
    )
    
    identified_intent: str = Field(
        description="The primary user intent (e.g., 'refund_eligibility', 'cancellation_rules', 'sla_breach', 'subscription_pricing')."
    )

    improved_query: str = Field(
        description="The optimized, keyword-dense query stripped of conversational filler, formulated specifically for vector similarity search."
    )