from pydantic import BaseModel, Field


class DraftResponseResult(BaseModel):
    """Schema for the AI-drafted customer response."""

    draft_response: str = Field(
        description=(
            "The full customer reply email, formatted with a proper greeting, empathetic acknowledgment, "
            "clear explanation grounded by inline citation tags [Ref-N], actionable next steps, and sign-off."
        )
    )