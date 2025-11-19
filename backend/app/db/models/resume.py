"""
Resume model for storing user resumes.
"""
from sqlalchemy import Column, Integer, String, Text, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from app.db.base import Base, TimestampMixin


class Resume(Base, TimestampMixin):
    """
    Resume model storing resume files and extracted text.
    """

    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

    # Resume metadata
    name = Column(String(255), nullable=False)  # User-friendly label (e.g., "Software Engineer Resume")
    file_path = Column(String(512), nullable=True)  # Path to uploaded file (PDF, DOCX, etc.)
    file_type = Column(String(50), nullable=True)  # e.g., "pdf", "docx", "txt"

    # Extracted text content
    raw_text = Column(Text, nullable=True)

    # Whether this is the default resume for auto-apply
    is_default = Column(Boolean, default=False)

    # Optional: vector embeddings for semantic search (future feature)
    # embedding = Column(Vector(384), nullable=True)  # Requires pgvector extension

    # Relationships
    user = relationship("User", back_populates="resumes")

    def __repr__(self):
        return f"<Resume(id={self.id}, user_id={self.user_id}, name='{self.name}')>"
