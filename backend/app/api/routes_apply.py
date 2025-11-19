"""
Auto-apply API routes.
"""
from fastapi import APIRouter, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from app.db.session import get_db
from app.services.jobs.apply_orchestrator import get_apply_orchestrator
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


class ApplyRequest(BaseModel):
    """Apply request schema."""

    job_id: int
    user_id: int
    resume_id: Optional[int] = None


@router.post("/")
async def auto_apply(
    request: ApplyRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """
    Trigger auto-apply for a job.
    Runs as a background task.
    """
    logger.info(f"Triggering auto-apply for job {request.job_id}, user {request.user_id}")

    # For MVP, using BackgroundTasks
    # In production, use Celery: auto_apply_task.delay(request.job_id, request.user_id, request.resume_id)

    async def run_apply():
        orchestrator = get_apply_orchestrator()
        await orchestrator.auto_apply_to_job(
            request.job_id,
            request.user_id,
            db,
            request.resume_id,
        )

    background_tasks.add_task(run_apply)

    return {"message": "Auto-apply started", "job_id": request.job_id}


@router.post("/tailor-resume")
async def tailor_resume(
    job_id: int,
    resume_id: int,
    db: Session = Depends(get_db),
):
    """
    Tailor a resume for a specific job.
    """
    from app.db.models import Job, Resume
    from app.services.resumes import get_tailoring_service

    job = db.query(Job).filter(Job.id == job_id).first()
    resume = db.query(Resume).filter(Resume.id == resume_id).first()

    if not job or not resume:
        return {"error": "Job or resume not found"}

    tailoring_service = get_tailoring_service()

    result = await tailoring_service.tailor_resume(
        resume_text=resume.raw_text or "",
        job_description=job.description or "",
        job_title=job.title,
        company_name=job.company,
    )

    return result
