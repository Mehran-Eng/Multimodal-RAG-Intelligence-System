"""
FastAPI application entry point.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

from app.config import get_settings
from app.database import init_db
from app.api.router import api_router
from app.services.vector_store import vector_store

# Setup basic logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    logger.info("Starting up Multimodal RAG API...")
    
    # Initialize DB tables
    await init_db()
    logger.info("Database initialized.")
    
    # Initialize Qdrant connection
    # Note: _ensure_collection is called implicitly on first use, 
    # but we can force it here
    try:
        vector_store._get_client()
        logger.info("Vector store initialized.")
    except Exception as e:
        logger.warning(f"Failed to initialize vector store on startup: {e}")
    
    yield
    
    logger.info("Shutting down...")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact frontend domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include master router
app.include_router(api_router)
