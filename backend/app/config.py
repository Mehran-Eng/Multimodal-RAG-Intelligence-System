"""
Application configuration — reads from .env file.
"""
from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional


class Settings(BaseSettings):
    """Central configuration for the entire application."""

    # ── App ─────────────────────────────────────────────────
    APP_NAME: str = "Multimodal RAG Document Intelligence"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # ── LLM (Google Gemini — Free Tier) ─────────────────────
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.0-flash"
    MAX_TOKENS_PER_REQUEST: int = 4096

    # ── Vector Database (Qdrant) ────────────────────────────
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    QDRANT_COLLECTION_NAME: str = "documents"
    QDRANT_MODE: str = "memory"  # "memory" or "server"
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384

    # ── Database ────────────────────────────────────────────
    DATABASE_URL: str = "sqlite+aiosqlite:///./ragdb.sqlite3"

    # ── Security ────────────────────────────────────────────
    SECRET_KEY: str = "change-me-in-production-please"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # ── RAG Settings ────────────────────────────────────────
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50
    TOP_K_RESULTS: int = 5
    MAX_CONTEXT_TOKENS: int = 8000

    # ── Upload Settings ─────────────────────────────────────
    MAX_FILE_SIZE_MB: int = 50
    ALLOWED_EXTENSIONS: str = "pdf,docx,xlsx,pptx,png,jpg,jpeg,txt"
    UPLOAD_DIR: str = "./uploads"

    @property
    def allowed_extensions_list(self) -> list[str]:
        return [ext.strip().lower() for ext in self.ALLOWED_EXTENSIONS.split(",")]

    @property
    def max_file_size_bytes(self) -> int:
        return self.MAX_FILE_SIZE_MB * 1024 * 1024

    class Config:
        env_file = "../.env"
        env_file_encoding = "utf-8"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()
