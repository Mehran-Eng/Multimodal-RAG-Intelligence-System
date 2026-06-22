"""
LLM Service — Google Gemini integration.
Handles answer generation with citation-enforced prompting.
Supports both regular and streaming responses.
"""
import logging
from typing import AsyncGenerator
import google.generativeai as genai
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

SYSTEM_PROMPT = """You are a precise document analysis assistant.
Answer the user's question using ONLY the provided context below.

Rules:
1. Always cite your source using [Page X] or [Slide X] format
2. If the answer is not in the context, say 'This information is not found in the provided documents.'
3. Never make up information or use outside knowledge
4. Be concise and structured in your answers
5. Use bullet points or numbered lists for complex answers
6. If data from tables is relevant, present it clearly
7. When multiple sources contain relevant info, synthesize and cite all

Context:
{context}
"""


class LLMService:
    """Google Gemini LLM integration for RAG answer generation."""

    def __init__(self):
        self._model = None

    def _get_model(self):
        """Lazy-initialize Gemini model."""
        if self._model is None:
            if not settings.GEMINI_API_KEY:
                raise ValueError(
                    "GEMINI_API_KEY not set. Get a free key at https://aistudio.google.com/apikey"
                )
            genai.configure(api_key=settings.GEMINI_API_KEY)
            self._model = genai.GenerativeModel(
                model_name=settings.GEMINI_MODEL,
                system_instruction=SYSTEM_PROMPT.replace("{context}", ""),
            )
            logger.info(f"Initialized Gemini model: {settings.GEMINI_MODEL}")
        return self._model

    def _build_context(self, chunks: list[dict]) -> str:
        """Build context string from retrieved chunks."""
        context_parts = []
        for i, chunk in enumerate(chunks):
            page_num = chunk.get("page_number", 0)
            doc_id = chunk.get("doc_id", 0)
            text = chunk.get("text", "")
            score = chunk.get("score", 0)

            context_parts.append(
                f"[Source {i+1} | Document {doc_id} | Page {page_num} | Relevance: {score:.3f}]\n{text}"
            )

        return "\n\n---\n\n".join(context_parts)

    async def generate_answer(
        self,
        question: str,
        chunks: list[dict],
    ) -> tuple[str, int]:
        """
        Generate a full answer with citations.

        Returns:
            Tuple of (answer_text, tokens_used)
        """
        model = self._get_model()
        context = self._build_context(chunks)

        prompt = f"""Context:
{context}

Question: {question}

Provide a detailed, well-cited answer based ONLY on the context above."""

        try:
            response = model.generate_content(
                prompt,
                generation_config=genai.GenerationConfig(
                    max_output_tokens=settings.MAX_TOKENS_PER_REQUEST,
                    temperature=0.1,
                ),
            )

            answer = response.text
            # Estimate tokens (Gemini doesn't always return exact counts)
            tokens_used = len(prompt.split()) + len(answer.split())

            return answer, tokens_used

        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            raise

    async def stream_answer(
        self,
        question: str,
        chunks: list[dict],
    ) -> AsyncGenerator[str, None]:
        """
        Stream answer tokens for SSE.

        Yields:
            Individual token strings
        """
        model = self._get_model()
        context = self._build_context(chunks)

        prompt = f"""Context:
{context}

Question: {question}

Provide a detailed, well-cited answer based ONLY on the context above."""

        try:
            response = model.generate_content(
                prompt,
                generation_config=genai.GenerationConfig(
                    max_output_tokens=settings.MAX_TOKENS_PER_REQUEST,
                    temperature=0.1,
                ),
                stream=True,
            )

            for chunk in response:
                if chunk.text:
                    yield chunk.text

        except Exception as e:
            logger.error(f"LLM streaming failed: {e}")
            yield f"\n\n[Error: {str(e)}]"


# Singleton
llm_service = LLMService()
