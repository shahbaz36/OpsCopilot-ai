from typing import Literal, Optional
from pydantic import BaseModel, Field


class PolicyComplianceResult(BaseModel):
    """Schema for evaluating customer request compliance against retrieved company policies."""

    determination: Literal["eligible", "ineligible", "escalation_required"] = Field(
        description=(
            "The operational determination: "
            "'eligible' (request fully complies with policy terms or documented exception clauses), "
            "'ineligible' (request clearly violates policy constraints or time limits), "
            "'escalation_required' (ambiguous policy, conflicting clauses, insufficient evidence, or discretion needed)."
        )
    )
    rule_cited: Optional[str] = Field(
        default=None,
        description="The specific policy section or clause name identified in the documentation (e.g. 'Section 4.2 - Software Defect Exception').",
    )
    reasoning: str = Field(
        description="A concise 1-2 sentence explanation contrasting the customer's situation with the cited policy rule.",
    )