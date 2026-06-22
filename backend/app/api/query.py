"""
Query endpoints — ask questions, stream answers, history, feedback.
"""
import json
import time
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.config import get_settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.models.document import Document
from app.models.conversation import Conversation
from app.schemas.query import (
    QueryRequest,
    QueryResponse,
    QueryStreamRequest,
    QueryHistoryItem,
    FeedbackRequest,
    FeedbackResponse,
    Citation,
)
from app.services.retriever import retriever
from app.services.llm_service import llm_service

router = APIRouter(prefix="/query", tags=["Query"])
settings = get_settings()


@router.post("/ask", response_model=QueryResponse)
async def ask_question(
    request: QueryRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Ask a question and get a full answer with citations."""
    start_time = time.time()

    # Validate documents belong to user
    for doc_id in request.doc_ids:
        result = await db.execute(
            select(Document).where(Document.id == doc_id, Document.user_id == current_user.id)
        )
        doc = result.scalar_one_or_none()
        if not doc:
            raise HTTPException(status_code=404, detail=f"Document {doc_id} not found")
        if doc.status != "ready":
            raise HTTPException(status_code=400, detail=f"Document '{doc.original_filename}' is still processing")

    # Retrieve relevant chunks
    chunks = await retriever.retrieve(
        query=request.question,
        doc_ids=request.doc_ids,
        top_k=request.top_k,
    )

    if not chunks:
        return QueryResponse(
            answer="No relevant information found in the selected documents.",
            citations=[],
            tokens_used=0,
            latency_ms=round((time.time() - start_time) * 1000, 2),
            query_id=0,
        )

    # Get document filenames for citations
    doc_names = {}
    for doc_id in request.doc_ids:
        result = await db.execute(select(Document).where(Document.id == doc_id))
        d = result.scalar_one_or_none()
        if d:
            doc_names[doc_id] = d.original_filename

    # Generate answer with LLM
    answer, tokens_used = await llm_service.generate_answer(
        question=request.question,
        chunks=chunks,
    )

    # Build citations
    citations = [
        Citation(
            doc_id=chunk["doc_id"],
            filename=doc_names.get(chunk["doc_id"], "Unknown"),
            page_number=chunk.get("page_number", 0),
            chunk_index=chunk.get("chunk_index", 0),
            text_preview=chunk.get("text", "")[:200],
            relevance_score=round(chunk.get("score", 0.0), 4),
        )
        for chunk in chunks
    ]

    latency_ms = round((time.time() - start_time) * 1000, 2)

    # Save to conversation history
    conv = Conversation(
        user_id=current_user.id,
        question=request.question,
        answer=answer,
        doc_ids=",".join(str(d) for d in request.doc_ids),
        citations=json.dumps([c.model_dump() for c in citations], default=str),
        tokens_used=tokens_used,
        latency_ms=latency_ms,
    )
    db.add(conv)
    await db.flush()
    await db.refresh(conv)

    return QueryResponse(
        answer=answer,
        citations=citations,
        tokens_used=tokens_used,
        latency_ms=latency_ms,
        query_id=conv.id,
    )


@router.post("/stream")
async def stream_answer(
    request: QueryStreamRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Stream answer tokens via Server-Sent Events (SSE)."""
    # Validate documents belong to user
    for doc_id in request.doc_ids:
        result = await db.execute(
            select(Document).where(Document.id == doc_id, Document.user_id == current_user.id)
        )
        doc = result.scalar_one_or_none()
        if not doc:
            raise HTTPException(status_code=404, detail=f"Document {doc_id} not found")
        if doc.status != "ready":
            raise HTTPException(status_code=400, detail=f"Document '{doc.original_filename}' is still processing")

    # Retrieve relevant chunks
    chunks = await retriever.retrieve(
        query=request.question,
        doc_ids=request.doc_ids,
        top_k=request.top_k,
    )

    # Get document filenames
    doc_names = {}
    for doc_id in request.doc_ids:
        result = await db.execute(select(Document).where(Document.id == doc_id))
        d = result.scalar_one_or_none()
        if d:
            doc_names[doc_id] = d.original_filename

    # Build citations data
    citations_data = [
        {
            "doc_id": chunk["doc_id"],
            "filename": doc_names.get(chunk["doc_id"], "Unknown"),
            "page_number": chunk.get("page_number", 0),
            "chunk_index": chunk.get("chunk_index", 0),
            "text_preview": chunk.get("text", "")[:200],
            "relevance_score": round(chunk.get("score", 0.0), 4),
        }
        for chunk in chunks
    ]

    async def event_generator():
        # Send citations first
        yield f"data: {json.dumps({'type': 'citations', 'data': citations_data})}\n\n"

        # Stream answer tokens
        full_answer = ""
        async for token in llm_service.stream_answer(
            question=request.question,
            chunks=chunks,
        ):
            full_answer += token
            yield f"data: {json.dumps({'type': 'token', 'data': token})}\n\n"

        # Send completion signal
        yield f"data: {json.dumps({'type': 'done', 'data': full_answer})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/history", response_model=list[QueryHistoryItem])
async def get_history(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get query history for current user."""
    result = await db.execute(
        select(Conversation)
        .where(Conversation.user_id == current_user.id)
        .order_by(Conversation.created_at.desc())
        .limit(50)
    )
    convs = result.scalars().all()
    return [
        QueryHistoryItem(
            query_id=c.id,
            question=c.question,
            answer=c.answer,
            created_at=c.created_at,
        )
        for c in convs
    ]


@router.post("/feedback", response_model=FeedbackResponse)
async def submit_feedback(
    request: FeedbackRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Submit feedback for a query response."""
    result = await db.execute(
        select(Conversation).where(
            Conversation.id == request.query_id,
            Conversation.user_id == current_user.id,
        )
    )
    conv = result.scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Query not found")

    conv.rating = request.rating
    conv.feedback = request.comment
    return FeedbackResponse()
