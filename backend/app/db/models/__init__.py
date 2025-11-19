"""
Database models package.
Import all models here for easy access and to ensure they're registered with SQLAlchemy.
"""
from app.db.models.user import User
from app.db.models.resume import Resume
from app.db.models.job import Job
from app.db.models.job_status import JobStatus, JobStatusEnum
from app.db.models.job_log import JobLog, LogLevel
from app.db.models.job_screenshot import JobScreenshot
from app.db.models.credential import JobBoardCredential
from app.db.models.llm_cache import LLMAnswerCache

__all__ = [
    "User",
    "Resume",
    "Job",
    "JobStatus",
    "JobStatusEnum",
    "JobLog",
    "LogLevel",
    "JobScreenshot",
    "JobBoardCredential",
    "LLMAnswerCache",
]
