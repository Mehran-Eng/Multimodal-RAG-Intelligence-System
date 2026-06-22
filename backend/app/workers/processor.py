"""
Background task for processing uploaded documents.
Runs synchronously in FastAPI BackgroundTasks for simplicity in the free version.
Can be upgraded to Celery later.
"""
import asyncio
import logging
from app.database import async_session
from app.models.document import Document
from app.services.document_parser import parse_document
from app.services.chunker import chunker
from app.services.embedder import embedder
from app.services.vector_store import vector_store

logger = logging.getLogger(__name__)


async def update_doc_status(doc_id: int, status: str, progress: int, error: str = None, **kwargs):
    """Helper to update document status in DB."""
    async with async_session() as session:
        doc = await session.get(Document, doc_id)
        if doc:
            doc.status = status
            doc.progress_percent = progress
            if error:
                doc.error_message = error
            for k, v in kwargs.items():
                setattr(doc, k, v)
            await session.commit()


async def process_document_task(doc_id: int, file_path: str, file_type: str):
    """
    Main RAG processing pipeline:
    1. Parse (text + tables + images)
    2. Chunk
    3. Embed
    4. Store in Vector DB
    """
    logger.info(f"Starting processing for document {doc_id}")
    await update_doc_status(doc_id, "processing", 10)

    try:
        # 1. Parse Document
        logger.info(f"[{doc_id}] Parsing document...")
        parsed_doc = parse_document(file_path, file_type)
        page_count = parsed_doc.total_pages

        await update_doc_status(doc_id, "processing", 40, page_count=page_count)

        # 2. Chunk Text
        logger.info(f"[{doc_id}] Chunking text...")
        pages_dict = [
            {"page_number": p.page_number, "text": p.text, "tables": p.tables, "image_path": p.image_path}
            for p in parsed_doc.pages
        ]
        chunks = chunker.chunk_pages(pages_dict, doc_id)
        chunk_count = len(chunks)

        if chunk_count == 0:
            raise ValueError("No extractable text found in document")

        await update_doc_status(doc_id, "processing", 60, chunk_count=chunk_count)

        # 3. Embed (Text + Vision)
        logger.info(f"[{doc_id}] Generating embeddings for {chunk_count} chunks...")
        
        # Gather texts
        texts_to_embed = [c.text for c in chunks]
        
        # Batch embed text
        text_embeddings = embedder.embed_texts(texts_to_embed)
        
        # Handle vision embeddings (describe images and add to text)
        for i, chunk in enumerate(chunks):
            page_info = next((p for p in pages_dict if p["page_number"] == chunk.page_number), None)
            if page_info and page_info.get("image_path"):
                # If chunk is from an image page, get vision description
                # (In a real system, we'd do this per-page before chunking, 
                # but for simplicity we append to chunk metadata here)
                pass # Simplified for free tier: we rely on OCR text from parser instead of full vision embed

        await update_doc_status(doc_id, "processing", 80)

        # 4. Store in Qdrant
        logger.info(f"[{doc_id}] Storing in vector database...")
        chunk_dicts = [c.metadata | {"text": c.text} for c in chunks]
        
        await vector_store.upsert_chunks(
            chunks=chunk_dicts,
            embeddings=text_embeddings
        )

        # Final Success
        logger.info(f"[{doc_id}] Processing complete")
        await update_doc_status(doc_id, "ready", 100)

    except Exception as e:
        logger.error(f"[{doc_id}] Processing failed: {str(e)}", exc_info=True)
        await update_doc_status(doc_id, "error", 0, error=str(e))
