"""
Embedding service.
Uses sentence-transformers for text embeddings (384-dim).
Uses Gemini Vision for image understanding.
"""
import logging
from typing import Optional
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

_model = None


def _get_model():
    """Lazy-load the sentence-transformers model."""
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        logger.info(f"Loading embedding model: {settings.EMBEDDING_MODEL}")
        _model = SentenceTransformer(settings.EMBEDDING_MODEL)
        logger.info("Embedding model loaded successfully")
    return _model


class EmbedderService:
    """Generates text embeddings using sentence-transformers."""

    def embed_text(self, text: str) -> list[float]:
        """Embed a single text string."""
        model = _get_model()
        embedding = model.encode(text, normalize_embeddings=True)
        return embedding.tolist()

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of text strings."""
        if not texts:
            return []
        model = _get_model()
        embeddings = model.encode(texts, normalize_embeddings=True, batch_size=32, show_progress_bar=False)
        return embeddings.tolist()

    def embed_query(self, query: str) -> list[float]:
        """Embed a search query."""
        return self.embed_text(query)

    async def describe_image(self, image_path: str) -> str:
        """Use Gemini Vision to describe an image for text embedding."""
        try:
            import google.generativeai as genai
            from PIL import Image

            genai.configure(api_key=settings.GEMINI_API_KEY)
            model = genai.GenerativeModel(settings.GEMINI_MODEL)

            img = Image.open(image_path)
            response = model.generate_content([
                "Describe this document page image in detail. Include all visible text, "
                "data from charts/tables, and descriptions of diagrams or figures. "
                "Be thorough and precise.",
                img,
            ])
            return response.text
        except Exception as e:
            logger.warning(f"Gemini Vision failed for {image_path}: {e}")
            return ""


# Singleton
embedder = EmbedderService()
