"""
LLMAnswerCache model for caching LLM responses to common questions.
"""
from sqlalchemy import Column, Integer, String, Text, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.db.base import Base, TimestampMixin


class LLMAnswerCache(Base, TimestampMixin):
    """
    LLMAnswerCache model for caching LLM-generated answers to application questions.
    This reduces costs by reusing answers to similar questions.
    """

    __tablename__ = "llm_answer_cache"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    # Question details
    question_text = Column(Text, nullable=False)
    question_hash = Column(String(64), nullable=False, index=True)  # SHA256 hash of normalized question

    # Context (optional, for more precise caching)
    company = Column(String(255), nullable=True)
    job_title = Column(String(512), nullable=True)

    # Answer
    answer_text = Column(Text, nullable=False)

    # Usage tracking
    hit_count = Column(Integer, default=0)  # How many times this cached answer was reused

    # Model info
    model_used = Column(String(100), nullable=True)  # e.g., "gpt-4o-mini", "claude-3-haiku"

    # Composite index for fast lookups
    __table_args__ = (
        Index("idx_user_question_hash", "user_id", "question_hash"),
    )

    # Relationships
    user = relationship("User")

    def __repr__(self):
        return f"<LLMAnswerCache(user_id={self.user_id}, question='{self.question_text[:50]}...')>"
