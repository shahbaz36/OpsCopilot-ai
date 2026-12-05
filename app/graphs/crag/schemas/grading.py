from typing import List
from pydantic import BaseModel, Field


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


class ChunkGradeItem(BaseModel):
    """Relevance grade for one chunk in a batch."""
    chunk_num: int = Field(
        description="The 0-based chunk number [N] from the prompt."
    )
    reasoning: str = Field(
        description="A brief 1-sentence explanation of why the chunk is or is not relevant."
    )
    is_relevant: bool = Field(
        description="True if the chunk contains information that helps answer the query, False otherwise."
    )
    score: float = Field(
        description="Relevance score from 0.0 (completely irrelevant) to 1.0 (directly answers query)."
    )


class BatchGradeResult(BaseModel):
    """Schema for evaluating all retrieved chunks in one call."""
    grades: List[ChunkGradeItem] = Field(
        description="Relevance evaluation for each numbered chunk in the batch."
    )