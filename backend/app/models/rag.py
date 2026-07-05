"""API and structured model contracts for SOP retrieval-augmented generation."""

from pydantic import BaseModel, Field


class RAGQuestion(BaseModel):
    """Question to answer exclusively from indexed SOP documents."""

    question: str = Field(min_length=3, max_length=1000)


class RAGSource(BaseModel):
    """Document passage used as evidence for an answer."""

    source: str
    page: int | None = None
    chunk_id: str
    excerpt: str
    distance: float


class RAGResponse(BaseModel):
    """Grounded SOP answer and its retrieved sources."""

    answer: str
    sources: list[RAGSource]


class IngestionResponse(BaseModel):
    """Summary of one PDF indexing operation."""

    files_received: int
    files_indexed: int
    files_skipped: int
    chunks_added: int


class GroundedAnswer(BaseModel):
    """Structured GPT response constrained to retrieved SOP context."""

    answer: str
