"""
JobStatus model for tracking application status.
"""
from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, Enum as SQLEnum
from sqlalchemy.orm import relationship
from app.db.base import Base, TimestampMixin
import enum


class JobStatusEnum(str, enum.Enum):
    """Job application status enumeration."""

    DISCOVERED = "discovered"  # Job found but not yet reviewed
    SHORTLISTED = "shortlisted"  # User marked as interesting
    APPLYING = "applying"  # Auto-apply in progress
    APPLIED = "applied"  # Successfully applied
    FAILED = "failed"  # Application failed
    REJECTED = "rejected"  # Received rejection
    INTERVIEW = "interview"  # Interview scheduled
    OFFER = "offer"  # Received offer
    ACCEPTED = "accepted"  # Offer accepted
    DECLINED = "declined"  # Offer declined
    WITHDRAWN = "withdrawn"  # Application withdrawn


class JobStatus(Base, TimestampMixin):
    """
    JobStatus model tracking the current status of each job application.
    One-to-one relationship with Job.
    """

    __tablename__ = "job_status"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)

    # Current status
    status = Column(SQLEnum(JobStatusEnum), default=JobStatusEnum.DISCOVERED, nullable=False, index=True)

    # Error tracking
    last_error_message = Column(Text, nullable=True)
    last_error_type = Column(String(255), nullable=True)  # e.g., "SelectorNotFound", "LoginFailed"

    # Timestamps
    last_attempt_at = Column(DateTime, nullable=True)
    applied_at = Column(DateTime, nullable=True)

    # Retry tracking
    attempt_count = Column(Integer, default=0)

    # Relationships
    job = relationship("Job", back_populates="status")

    def __repr__(self):
        return f"<JobStatus(job_id={self.job_id}, status='{self.status}')>"
