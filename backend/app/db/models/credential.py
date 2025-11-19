"""
JobBoardCredential model for storing encrypted credentials for job platforms.
"""
from sqlalchemy import Column, Integer, String, ForeignKey, JSON, DateTime, LargeBinary
from sqlalchemy.orm import relationship
from app.db.base import Base, TimestampMixin


class JobBoardCredential(Base, TimestampMixin):
    """
    JobBoardCredential model for storing encrypted login credentials for job platforms.
    Passwords are encrypted using Fernet symmetric encryption.
    """

    __tablename__ = "job_board_credentials"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    # Platform identifier
    provider = Column(String(100), nullable=False, index=True)  # e.g., "linkedin", "indeed", "greenhouse"

    # Login credentials
    username = Column(String(255), nullable=False)  # Email or username
    encrypted_password = Column(LargeBinary, nullable=False)  # Encrypted password

    # Additional metadata
    # Example: {
    #   "security_questions": {...},
    #   "two_factor_enabled": true,
    #   "backup_codes": [...],
    #   "last_login_success": "2024-01-15T10:30:00Z",
    #   "login_failures": 0,
    # }
    metadata = Column(JSON, nullable=True, default=dict)

    # Status tracking
    is_active = Column(Integer, default=1)  # Using Integer for better compatibility (1=active, 0=inactive)
    last_verified_at = Column(DateTime, nullable=True)

    # Unique constraint: one credential per provider per user
    __table_args__ = (
        {"schema": None},
    )

    # Relationships
    user = relationship("User", back_populates="credentials")

    def __repr__(self):
        return f"<JobBoardCredential(user_id={self.user_id}, provider='{self.provider}', username='{self.username}')>"
