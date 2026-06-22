"""
Pydantic v2 schemas for query endpoints.
"""
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


class Citation(BaseModel):
    doc_id: int
    filename: str
    page_number: int
    chunk_index: int
    text_preview: str
    relevance_score: float


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    doc_ids: list[int] = Field(..., min_length=1)
    top_k: int = Field(default=5, ge=1, le=20)


class QueryResponse(BaseModel):
    answer: str
    citations: list[Citation]
    tokens_used: int
    latency_ms: float
    query_id: int


class QueryStreamRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    doc_ids: list[int] = Field(..., min_length=1)
    top_k: int = Field(default=5, ge=1, le=20)


class QueryHistoryItem(BaseModel):
    query_id: int
    question: str
    answer: str
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class FeedbackRequest(BaseModel):
    query_id: int
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = None


class FeedbackResponse(BaseModel):
    success: bool = True
