"""
Qdrant vector store wrapper.
Supports both in-memory mode (dev) and server mode (production).
"""
import logging
from typing import Optional
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class VectorStoreService:
    """Manages Qdrant vector database operations."""

    def __init__(self):
        self._client: Optional[QdrantClient] = None
        self._initialized = False

    def _get_client(self) -> QdrantClient:
        """Lazy-initialize Qdrant client."""
        if self._client is None:
            if settings.QDRANT_MODE == "memory":
                logger.info("Initializing Qdrant in-memory mode")
                self._client = QdrantClient(":memory:")
            else:
                logger.info(f"Connecting to Qdrant at {settings.QDRANT_HOST}:{settings.QDRANT_PORT}")
                self._client = QdrantClient(
                    host=settings.QDRANT_HOST,
                    port=settings.QDRANT_PORT,
                )
            self._ensure_collection()
        return self._client

    def _ensure_collection(self):
        """Create collection if it doesn't exist."""
        if self._initialized:
            return

        client = self._client
        collection_name = settings.QDRANT_COLLECTION_NAME

        collections = client.get_collections().collections
        exists = any(c.name == collection_name for c in collections)

        if not exists:
            client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(
                    size=settings.EMBEDDING_DIMENSION,
                    distance=Distance.COSINE,
                ),
            )
            logger.info(f"Created Qdrant collection: {collection_name}")
        else:
            logger.info(f"Qdrant collection exists: {collection_name}")

        self._initialized = True

    async def upsert_chunks(
        self,
        chunks: list[dict],
        embeddings: list[list[float]],
    ) -> int:
        """
        Store chunk embeddings in Qdrant.

        Args:
            chunks: List of chunk metadata dicts
            embeddings: Corresponding embedding vectors

        Returns:
            Number of points upserted
        """
        client = self._get_client()

        points = []
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            point_id = chunk.get("point_id", hash(f"{chunk['doc_id']}_{chunk['chunk_index']}") % (2**63))
            # Ensure positive ID
            if point_id < 0:
                point_id = abs(point_id)

            points.append(PointStruct(
                id=point_id,
                vector=embedding,
                payload={
                    "doc_id": chunk["doc_id"],
                    "page_number": chunk.get("page_number", 0),
                    "chunk_index": chunk.get("chunk_index", i),
                    "text": chunk.get("text", ""),
                    "text_preview": chunk.get("text", "")[:200],
                    "has_table": chunk.get("has_table", False),
                },
            ))

        # Batch upsert
        batch_size = 100
        for batch_start in range(0, len(points), batch_size):
            batch = points[batch_start:batch_start + batch_size]
            client.upsert(
                collection_name=settings.QDRANT_COLLECTION_NAME,
                points=batch,
            )

        logger.info(f"Upserted {len(points)} vectors to Qdrant")
        return len(points)

    async def search(
        self,
        query_vector: list[float],
        doc_ids: list[int],
        top_k: int = 5,
    ) -> list[dict]:
        """
        Search for similar chunks.

        Args:
            query_vector: Query embedding
            doc_ids: Filter to these document IDs
            top_k: Number of results

        Returns:
            List of matched chunk dicts with scores
        """
        client = self._get_client()

        # Build filter for doc_ids
        should_conditions = [
            FieldCondition(key="doc_id", match=MatchValue(value=doc_id))
            for doc_id in doc_ids
        ]

        results = client.search(
            collection_name=settings.QDRANT_COLLECTION_NAME,
            query_vector=query_vector,
            query_filter=Filter(should=should_conditions) if should_conditions else None,
            limit=top_k,
        )

        return [
            {
                "doc_id": hit.payload.get("doc_id"),
                "page_number": hit.payload.get("page_number", 0),
                "chunk_index": hit.payload.get("chunk_index", 0),
                "text": hit.payload.get("text", ""),
                "text_preview": hit.payload.get("text_preview", ""),
                "has_table": hit.payload.get("has_table", False),
                "score": hit.score,
            }
            for hit in results
        ]

    async def delete_document_vectors(self, doc_id: int):
        """Delete all vectors for a document."""
        client = self._get_client()
        client.delete(
            collection_name=settings.QDRANT_COLLECTION_NAME,
            points_selector=Filter(
                must=[FieldCondition(key="doc_id", match=MatchValue(value=doc_id))]
            ),
        )
        logger.info(f"Deleted vectors for document {doc_id}")

    async def get_collection_info(self) -> dict:
        """Get collection stats."""
        client = self._get_client()
        info = client.get_collection(settings.QDRANT_COLLECTION_NAME)
        return {
            "vectors_count": info.vectors_count,
            "points_count": info.points_count,
        }


# Singleton
vector_store = VectorStoreService()
