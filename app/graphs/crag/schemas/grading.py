from pydantic import BaseModel, Field\

class GradeResult(BaseModel):
    """Schema for evaluating document chunk relevance."""
    reasoning: str = Field(
        description="A brief 1-sentence explanation of why the document is or is not relevant to the query."
    )
    is_relevant: bool = Field(
        description="True if the chunk contains information that helps answer the query, False otherwise."
    )
    score: float = Field(
        description="Relevance score from 0.0 (completely irrelevant) to 1.0 (directly answers query)."
    )