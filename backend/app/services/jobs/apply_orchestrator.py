"""
Auto-apply orchestrator that coordinates the application process.
"""
from typing import Optional
from datetime import datetime
from playwright.async_api import async_playwright
from sqlalchemy.orm import Session
from app.db.models import Job, User, Resume, JobStatus, JobStatusEnum, JobLog, LogLevel, JobScreenshot, JobBoardCredential
from app.services.llm import get_llm_router
from app.services.apply_strategies.greenhouse_apply import GreenhouseApplyStrategy
from app.core.logging import get_logger
from app.core.config import settings
from app.core.security import get_credential_encryptor
import uuid

logger = get_logger(__name__)


class AutoApplyOrchestrator:
    """
    Orchestrates the auto-apply process for jobs.
    """

    def __init__(self):
        """Initialize orchestrator."""
        self.llm_router = get_llm_router()
        self.strategies = [
            GreenhouseApplyStrategy(self.llm_router),
            # Add more strategies here (LinkedInApplyStrategy, etc.)
        ]

    async def auto_apply_to_job(
        self,
        job_id: int,
        user_id: int,
        db: Session,
        resume_id: Optional[int] = None,
    ) -> bool:
        """
        Automatically apply to a job.

        Args:
            job_id: Job ID
            user_id: User ID
            db: Database session
            resume_id: Specific resume to use (None = default)

        Returns:
            True if successful
        """
        correlation_id = str(uuid.uuid4())

        try:
            # Get job, user, and resume
            job = db.query(Job).filter(Job.id == job_id, Job.user_id == user_id).first()
            if not job:
                logger.error(f"Job {job_id} not found for user {user_id}")
                return False

            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                logger.error(f"User {user_id} not found")
                return False

            # Get resume
            if resume_id:
                resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == user_id).first()
            else:
                resume = db.query(Resume).filter(Resume.user_id == user_id, Resume.is_default == True).first()

            if not resume:
                # Fallback: get any resume
                resume = db.query(Resume).filter(Resume.user_id == user_id).first()

            if not resume:
                self._log_job(
                    db, job_id, LogLevel.ERROR, "No resume found for user", correlation_id
                )
                return False

            logger.info(
                f"Starting auto-apply for job {job_id}",
                job_title=job.title,
                company=job.company,
                correlation_id=correlation_id,
            )

            # Update status to APPLYING
            job_status = db.query(JobStatus).filter(JobStatus.job_id == job_id).first()
            if not job_status:
                job_status = JobStatus(job_id=job_id)
                db.add(job_status)

            job_status.status = JobStatusEnum.APPLYING
            job_status.last_attempt_at = datetime.utcnow()
            job_status.attempt_count += 1
            db.commit()

            self._log_job(db, job_id, LogLevel.INFO, f"Starting auto-apply attempt #{job_status.attempt_count}", correlation_id)

            # Find appropriate strategy
            strategy = None
            for strat in self.strategies:
                if strat.supports(job):
                    strategy = strat
                    break

            if not strategy:
                self._log_job(
                    db, job_id, LogLevel.ERROR, f"No auto-apply strategy found for platform: {job.platform_type}", correlation_id
                )
                job_status.status = JobStatusEnum.FAILED
                job_status.last_error_message = "No compatible auto-apply strategy"
                job_status.last_error_type = "UnsupportedPlatform"
                db.commit()
                return False

            # Get credentials if needed
            credentials = None
            if job.source:
                cred = db.query(JobBoardCredential).filter(
                    JobBoardCredential.user_id == user_id,
                    JobBoardCredential.provider == job.source,
                ).first()

                if cred:
                    encryptor = get_credential_encryptor()
                    credentials = {
                        "username": cred.username,
                        "password": encryptor.decrypt(cred.encrypted_password),
                    }

            # Execute auto-apply
            async with async_playwright() as playwright:
                browser = await playwright.chromium.launch(headless=settings.BROWSER_HEADLESS)
                page = await browser.new_page()

                try:
                    # Run strategy
                    result = await strategy.auto_apply(page, job, user, resume, credentials)

                    # Save screenshots
                    for screenshot_path in result.screenshots:
                        screenshot = JobScreenshot(
                            job_id=job_id,
                            stage=screenshot_path.split('/')[-1].split('_')[0],
                            file_path=screenshot_path,
                            correlation_id=correlation_id,
                        )
                        db.add(screenshot)

                    # Update status based on result
                    if result.success:
                        job_status.status = JobStatusEnum.APPLIED
                        job_status.applied_at = datetime.utcnow()
                        job_status.last_error_message = None
                        job_status.last_error_type = None
                        self._log_job(db, job_id, LogLevel.INFO, result.message, correlation_id)
                    else:
                        job_status.status = JobStatusEnum.FAILED
                        job_status.last_error_message = result.message
                        job_status.last_error_type = result.error_type
                        self._log_job(db, job_id, LogLevel.ERROR, result.message, correlation_id, {"error_type": result.error_type})

                    db.commit()

                    logger.info(
                        f"Auto-apply completed for job {job_id}",
                        success=result.success,
                        message=result.message,
                    )

                    return result.success

                finally:
                    await page.close()
                    await browser.close()

        except Exception as e:
            logger.error(f"Auto-apply orchestration failed for job {job_id}: {e}", exc_info=True)

            # Update status
            job_status = db.query(JobStatus).filter(JobStatus.job_id == job_id).first()
            if job_status:
                job_status.status = JobStatusEnum.FAILED
                job_status.last_error_message = str(e)
                job_status.last_error_type = type(e).__name__
                db.commit()

            self._log_job(db, job_id, LogLevel.ERROR, f"Exception during auto-apply: {str(e)}", correlation_id)

            return False

    def _log_job(
        self,
        db: Session,
        job_id: int,
        level: LogLevel,
        message: str,
        correlation_id: str,
        metadata: Optional[dict] = None,
    ):
        """Helper to log job actions."""
        log = JobLog(
            job_id=job_id,
            level=level,
            message=message,
            correlation_id=correlation_id,
            metadata=metadata or {},
        )
        db.add(log)
        db.commit()


# Global orchestrator instance
_orchestrator = None


def get_apply_orchestrator() -> AutoApplyOrchestrator:
    """Get or create global auto-apply orchestrator instance."""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = AutoApplyOrchestrator()
    return _orchestrator
