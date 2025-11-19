"""
JobLog model for detailed logging of job application actions.
"""
from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, JSON, Enum as SQLEnum
from sqlalchemy.orm import relationship
from app.db.base import Base
from datetime import datetime
import enum


class LogLevel(str, enum.Enum):
    """Log level enumeration."""

    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class JobLog(Base):
    """
    JobLog model for storing detailed logs per job application.
    """

    __tablename__ = "job_logs"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True)

    # Log details
    level = Column(SQLEnum(LogLevel), default=LogLevel.INFO, nullable=False, index=True)
    message = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # Additional context stored as JSON
    # Example: {
    #   "action": "fill_field",
    #   "field_name": "email",
    #   "selector": "input[name='email']",
    #   "stack_trace": "...",
    #   "response_status": 200,
    # }
    metadata = Column(JSON, nullable=True, default=dict)

    # Optional: correlation ID for grouping related logs
    correlation_id = Column(String(100), nullable=True, index=True)

    # Relationships
    job = relationship("Job", back_populates="logs")

    def __repr__(self):
        return f"<JobLog(job_id={self.job_id}, level='{self.level}', message='{self.message[:50]}')>"
