"""
Pydantic v2 schemas for document endpoints.
"""
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


class DocumentUploadResponse(BaseModel):
    doc_id: int
    filename: str
    status: str = "processing"


class DocumentResponse(BaseModel):
    doc_id: int
    filename: str
    original_filename: str
    file_type: str
    file_size: int
    status: str
    progress_percent: int
    page_count: int
    chunk_count: int
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class DocumentStatusResponse(BaseModel):
    doc_id: int
    status: str
    progress_percent: int
    chunk_count: int
    error_message: Optional[str] = None


class DocumentDeleteResponse(BaseModel):
    success: bool = True
    message: str = "Document deleted successfully"
