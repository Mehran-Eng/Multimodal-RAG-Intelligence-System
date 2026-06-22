"""
Retriever service.
Performs similarity search against Qdrant and returns ranked chunks.
"""
import logging
from app.services.embedder import embedder
from app.services.vector_store import vector_store
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class RetrieverService:
    """Retrieves relevant document chunks for a query."""

    async def retrieve(
        self,
        query: str,
        doc_ids: list[int],
        top_k: int = 5,
    ) -> list[dict]:
        """
        Embed query, search Qdrant, return top-K chunks.

        Args:
            query: User's question
            doc_ids: Document IDs to search within
            top_k: Number of results to return

        Returns:
            List of chunk dicts with text, metadata, and scores
        """
        if not doc_ids:
            return []

        # Embed the query
        query_vector = embedder.embed_query(query)

        # Search Qdrant
        results = await vector_store.search(
            query_vector=query_vector,
            doc_ids=doc_ids,
            top_k=top_k * 2,  # Fetch more for re-ranking
        )

        if not results:
            logger.info(f"No results found for query: {query[:100]}")
            return []

        # Simple re-ranking by score (cross-encoder can be added later)
        results.sort(key=lambda x: x.get("score", 0), reverse=True)

        # Take top_k
        top_results = results[:top_k]

        logger.info(
            f"Retrieved {len(top_results)} chunks for query: {query[:80]}... "
            f"(scores: {[round(r['score'], 3) for r in top_results]})"
        )

        return top_results


# Singleton
retriever = RetrieverService()
