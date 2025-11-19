"""
User model for storing user profile and preferences.
"""
from sqlalchemy import Column, Integer, String, JSON, Boolean
from sqlalchemy.orm import relationship
from app.db.base import Base, TimestampMixin


class User(Base, TimestampMixin):
    """
    User model storing profile information and job search preferences.
    """

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    phone = Column(String(50), nullable=True)
    location = Column(String(255), nullable=True)

    # Job search preferences stored as JSON
    # Example: {
    #   "roles": ["Software Engineer", "Data Scientist"],
    #   "keywords": ["python", "machine learning"],
    #   "locations": ["San Francisco", "Remote"],
    #   "remote_preference": "remote_only",  # remote_only, hybrid, on_site, any
    #   "salary_min": 100000,
    #   "salary_max": 200000,
    #   "experience_level": "mid",  # entry, mid, senior, lead
    #   "job_types": ["full_time"],  # full_time, part_time, contract, internship
    # }
    preferences = Column(JSON, nullable=True, default=dict)

    # Settings
    is_active = Column(Boolean, default=True)

    # Additional profile data (e.g., LinkedIn URL, GitHub, portfolio)
    profile_data = Column(JSON, nullable=True, default=dict)

    # Relationships
    resumes = relationship("Resume", back_populates="user", cascade="all, delete-orphan")
    jobs = relationship("Job", back_populates="user", cascade="all, delete-orphan")
    credentials = relationship("JobBoardCredential", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User(id={self.id}, email='{self.email}', name='{self.name}')>"
