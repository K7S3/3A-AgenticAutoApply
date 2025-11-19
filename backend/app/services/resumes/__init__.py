"""
Resume services package.
"""
from app.services.resumes.tailoring import ResumeTailoringService, get_tailoring_service

__all__ = ["ResumeTailoringService", "get_tailoring_service"]
