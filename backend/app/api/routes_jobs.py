"""
Job API routes.
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.db.session import get_db
from app.db.models import Job, JobStatus, JobLog, JobScreenshot
from app.workers.tasks_jobs import discover_jobs_task
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


class JobResponse(BaseModel):
    """Job response schema."""

    id: int
    title: str
    company: str
    location: Optional[str]
    job_url: str
    source: str
    platform_type: Optional[str]
    discovered_at: Optional[datetime]
    status: Optional[str] = None

    class Config:
        from_attributes = True


class JobDetailResponse(JobResponse):
    """Detailed job response with description."""

    description: Optional[str]
    metadata: dict


class JobLogResponse(BaseModel):
    """Job log response schema."""

    id: int
    level: str
    message: str
    timestamp: datetime
    metadata: dict

    class Config:
        from_attributes = True


@router.get("/{job_id}", response_model=JobDetailResponse)
def get_job(job_id: int, db: Session = Depends(get_db)):
    """Get job by ID."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Attach status
    response = JobDetailResponse.model_validate(job)
    if job.status:
        response.status = job.status.status.value

    return response


@router.get("/", response_model=List[JobResponse])
def list_jobs(
    user_id: int,
    status: Optional[str] = None,
    source: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    """List jobs for a user with filters."""
    query = db.query(Job).filter(Job.user_id == user_id)

    if status:
        query = query.join(JobStatus).filter(JobStatus.status == status)

    if source:
        query = query.filter(Job.source == source)

    jobs = query.order_by(Job.discovered_at.desc()).offset(offset).limit(limit).all()

    # Attach status to each job
    results = []
    for job in jobs:
        job_dict = JobResponse.model_validate(job).model_dump()
        if job.status:
            job_dict["status"] = job.status.status.value
        results.append(JobResponse(**job_dict))

    return results


@router.post("/discover")
async def discover_jobs(
    user_id: int,
    platforms: Optional[List[str]] = None,
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db),
):
    """
    Trigger job discovery for a user.
    Runs as a background task.
    """
    # Trigger Celery task (in MVP, using BackgroundTasks instead)
    # In production, use: discover_jobs_task.delay(user_id, platforms)

    logger.info(f"Triggering job discovery for user {user_id}")

    # For MVP, we'll use FastAPI BackgroundTasks
    # In production, replace with Celery
    from app.services.jobs.discovery import get_discovery_service

    async def run_discovery():
        service = get_discovery_service()
        await service.discover_jobs_for_user(user_id, db, platforms)

    background_tasks.add_task(run_discovery)

    return {"message": "Job discovery started", "user_id": user_id}


@router.get("/{job_id}/logs", response_model=List[JobLogResponse])
def get_job_logs(job_id: int, db: Session = Depends(get_db)):
    """Get logs for a job."""
    logs = db.query(JobLog).filter(JobLog.job_id == job_id).order_by(JobLog.timestamp.desc()).all()
    return logs


@router.get("/{job_id}/screenshots")
def get_job_screenshots(job_id: int, db: Session = Depends(get_db)):
    """Get screenshots for a job."""
    screenshots = db.query(JobScreenshot).filter(JobScreenshot.job_id == job_id).order_by(JobScreenshot.timestamp).all()
    return [{"id": s.id, "stage": s.stage, "file_path": s.file_path, "timestamp": s.timestamp} for s in screenshots]
