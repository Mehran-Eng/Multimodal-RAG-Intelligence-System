"""
Text chunking service.
Uses LangChain RecursiveCharacterTextSplitter for intelligent chunking.
"""
import logging
from dataclasses import dataclass
from typing import Optional
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


@dataclass
class TextChunk:
    """A single text chunk with metadata."""
    text: str
    doc_id: int
    page_number: int
    chunk_index: int
    char_count: int
    metadata: dict


class ChunkerService:
    """Splits parsed document text into overlapping chunks for embedding."""

    def __init__(self):
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""],
            is_separator_regex=False,
        )

    def chunk_pages(
        self,
        pages: list[dict],
        doc_id: int,
    ) -> list[TextChunk]:
        """
        Split parsed pages into chunks.

        Args:
            pages: List of dicts with 'page_number', 'text', 'tables'
            doc_id: Document ID for metadata

        Returns:
            List of TextChunk objects
        """
        all_chunks = []
        chunk_index = 0

        for page in pages:
            page_number = page.get("page_number", 0)
            text = page.get("text", "")
            tables = page.get("tables", [])

            # Combine text with table content
            full_text = text
            if tables:
                table_section = "\n\n[TABLE DATA]\n" + "\n---\n".join(tables)
                full_text += table_section

            if not full_text.strip():
                continue

            # Split into chunks
            splits = self.splitter.split_text(full_text)

            for split_text in splits:
                if not split_text.strip():
                    continue

                all_chunks.append(TextChunk(
                    text=split_text,
                    doc_id=doc_id,
                    page_number=page_number,
                    chunk_index=chunk_index,
                    char_count=len(split_text),
                    metadata={
                        "doc_id": doc_id,
                        "page_number": page_number,
                        "chunk_index": chunk_index,
                        "has_table": bool(tables),
                    },
                ))
                chunk_index += 1

        logger.info(f"Document {doc_id}: {len(all_chunks)} chunks created from {len(pages)} pages")
        return all_chunks


# Singleton instance
chunker = ChunkerService()
