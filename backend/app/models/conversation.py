"""
Conversation / Query History ORM model.
"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Float
from sqlalchemy.sql import func
from app.database import Base


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    doc_ids = Column(String(500), nullable=False)  # comma-separated doc IDs
    citations = Column(Text, nullable=True)  # JSON string of citations
    tokens_used = Column(Integer, default=0)
    rating = Column(Integer, nullable=True)  # 1-5 user rating
    feedback = Column(Text, nullable=True)
    latency_ms = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
