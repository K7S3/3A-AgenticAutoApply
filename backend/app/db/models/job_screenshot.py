"""
JobScreenshot model for storing screenshots during application process.
"""
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from app.db.base import Base
from datetime import datetime


class JobScreenshot(Base):
    """
    JobScreenshot model for storing screenshots taken during auto-apply.
    """

    __tablename__ = "job_screenshots"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True)

    # Screenshot metadata
    stage = Column(String(100), nullable=False)  # e.g., "before_apply", "form_page_1", "on_error", "after_submit"
    file_path = Column(String(512), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Optional: correlation ID to match with logs
    correlation_id = Column(String(100), nullable=True, index=True)

    # Relationships
    job = relationship("Job", back_populates="screenshots")

    def __repr__(self):
        return f"<JobScreenshot(job_id={self.job_id}, stage='{self.stage}')>"
