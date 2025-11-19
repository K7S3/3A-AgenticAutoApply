"""
Job model for storing discovered jobs.
"""
from sqlalchemy import Column, Integer, String, Text, ForeignKey, Float, JSON, DateTime
from sqlalchemy.orm import relationship
from app.db.base import Base, TimestampMixin


class Job(Base, TimestampMixin):
    """
    Job model storing discovered job postings.
    """

    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    # Job details
    title = Column(String(512), nullable=False, index=True)
    company = Column(String(255), nullable=False, index=True)
    location = Column(String(255), nullable=True)
    job_url = Column(Text, nullable=False, unique=True)  # Unique to avoid duplicates

    # Job description and metadata
    description = Column(Text, nullable=True)
    salary_min = Column(Float, nullable=True)
    salary_max = Column(Float, nullable=True)
    salary_currency = Column(String(10), nullable=True, default="USD")

    # Source information
    source = Column(String(100), nullable=False, index=True)  # e.g., "linkedin", "greenhouse", "duckduckgo"
    platform_type = Column(String(100), nullable=True)  # Detected ATS: "workday", "greenhouse", "lever", etc.

    # Discovery metadata
    discovered_at = Column(DateTime, nullable=True)
    search_query = Column(String(512), nullable=True)  # What search led to this job

    # Additional structured data
    # Example: {
    #   "employment_type": "full_time",
    #   "experience_level": "mid",
    #   "remote_type": "remote",
    #   "benefits": ["health insurance", "401k"],
    #   "skills_required": ["python", "sql"],
    # }
    metadata = Column(JSON, nullable=True, default=dict)

    # Relationships
    user = relationship("User", back_populates="jobs")
    status = relationship("JobStatus", back_populates="job", uselist=False, cascade="all, delete-orphan")
    logs = relationship("JobLog", back_populates="job", cascade="all, delete-orphan")
    screenshots = relationship("JobScreenshot", back_populates="job", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Job(id={self.id}, title='{self.title}', company='{self.company}')>"
