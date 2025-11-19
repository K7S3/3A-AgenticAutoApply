"""
Celery tasks for auto-apply.
"""
import asyncio
from typing import Optional
from app.workers.celery_app import celery_app
from app.db.session import SessionLocal
from app.services.jobs.apply_orchestrator import get_apply_orchestrator
from app.core.logging import get_logger

logger = get_logger(__name__)


@celery_app.task(name="auto_apply")
def auto_apply_task(job_id: int, user_id: int, resume_id: Optional[int] = None):
    """
    Celery task to auto-apply to a job.

    Args:
        job_id: Job ID
        user_id: User ID
        resume_id: Resume ID (optional)
    """
    logger.info(f"Starting auto-apply task for job {job_id}, user {user_id}")

    db = SessionLocal()
    try:
        # Run async auto-apply in sync context
        orchestrator = get_apply_orchestrator()
        loop = asyncio.get_event_loop()
        success = loop.run_until_complete(orchestrator.auto_apply_to_job(job_id, user_id, db, resume_id))

        logger.info(f"Auto-apply task completed for job {job_id}. Success: {success}")
        return {"job_id": job_id, "success": success}

    except Exception as e:
        logger.error(f"Auto-apply task failed for job {job_id}: {e}", exc_info=True)
        raise

    finally:
        db.close()


@celery_app.task(name="batch_auto_apply")
def batch_auto_apply_task(user_id: int, max_applications: int = 10):
    """
    Apply to multiple shortlisted jobs for a user.

    Args:
        user_id: User ID
        max_applications: Maximum number of applications to submit
    """
    logger.info(f"Starting batch auto-apply for user {user_id}")

    db = SessionLocal()
    try:
        from app.db.models import Job, JobStatus, JobStatusEnum

        # Get shortlisted jobs
        shortlisted = (
            db.query(Job)
            .join(JobStatus)
            .filter(Job.user_id == user_id, JobStatus.status == JobStatusEnum.SHORTLISTED)
            .limit(max_applications)
            .all()
        )

        logger.info(f"Found {len(shortlisted)} shortlisted jobs for user {user_id}")

        # Trigger auto-apply for each job
        for job in shortlisted:
            auto_apply_task.delay(job.id, user_id)

        return {"user_id": user_id, "jobs_queued": len(shortlisted)}

    finally:
        db.close()
