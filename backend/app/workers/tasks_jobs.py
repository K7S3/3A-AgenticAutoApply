"""
Celery tasks for job discovery and management.
"""
import asyncio
from typing import Optional, List
from app.workers.celery_app import celery_app
from app.db.session import SessionLocal
from app.services.jobs.discovery import get_discovery_service
from app.core.logging import get_logger

logger = get_logger(__name__)


@celery_app.task(name="discover_jobs")
def discover_jobs_task(user_id: int, platforms: Optional[List[str]] = None):
    """
    Celery task to discover jobs for a user.

    Args:
        user_id: User ID
        platforms: List of platforms to search
    """
    logger.info(f"Starting job discovery task for user {user_id}")

    db = SessionLocal()
    try:
        # Run async discovery in sync context
        service = get_discovery_service()
        loop = asyncio.get_event_loop()
        jobs = loop.run_until_complete(service.discover_jobs_for_user(user_id, db, platforms))

        logger.info(f"Job discovery task completed for user {user_id}. Found {len(jobs)} jobs.")
        return {"user_id": user_id, "jobs_found": len(jobs)}

    except Exception as e:
        logger.error(f"Job discovery task failed for user {user_id}: {e}", exc_info=True)
        raise

    finally:
        db.close()


@celery_app.task(name="discover_jobs_scheduled")
def discover_jobs_scheduled():
    """
    Scheduled task to discover jobs for all active users.
    Configure in Celery Beat schedule.
    """
    logger.info("Starting scheduled job discovery for all users")

    db = SessionLocal()
    try:
        from app.db.models import User

        active_users = db.query(User).filter(User.is_active == True).all()

        for user in active_users:
            # Trigger discovery task for each user
            discover_jobs_task.delay(user.id)

        logger.info(f"Triggered discovery for {len(active_users)} active users")
        return {"users_processed": len(active_users)}

    finally:
        db.close()
