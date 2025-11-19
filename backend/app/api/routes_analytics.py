"""
Analytics API routes for statistics and data visualization.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, case
from typing import List, Dict
from datetime import datetime, timedelta
from app.db.session import get_db
from app.db.models import Job, JobStatus, JobStatusEnum
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get("/{user_id}/stats")
def get_stats(user_id: int, db: Session = Depends(get_db)):
    """Get overall statistics for a user."""

    # Total jobs discovered
    total_jobs = db.query(Job).filter(Job.user_id == user_id).count()

    # Jobs by status
    status_counts = db.query(
        JobStatus.status,
        func.count(JobStatus.id)
    ).join(Job).filter(
        Job.user_id == user_id
    ).group_by(JobStatus.status).all()

    status_dict = {status.value: 0 for status in JobStatusEnum}
    for status, count in status_counts:
        status_dict[status.value] = count

    # Success rate
    applied = status_dict.get('applied', 0)
    failed = status_dict.get('failed', 0)
    total_attempts = applied + failed
    success_rate = (applied / total_attempts * 100) if total_attempts > 0 else 0

    # Jobs by source
    jobs_by_source = db.query(
        Job.source,
        func.count(Job.id)
    ).filter(
        Job.user_id == user_id
    ).group_by(Job.source).all()

    return {
        "total_jobs": total_jobs,
        "status_counts": status_dict,
        "success_rate": round(success_rate, 1),
        "jobs_by_source": {source: count for source, count in jobs_by_source},
        "total_applied": status_dict.get('applied', 0),
        "total_failed": status_dict.get('failed', 0),
    }


@router.get("/{user_id}/applications-over-time")
def get_applications_over_time(
    user_id: int,
    days: int = 30,
    db: Session = Depends(get_db)
):
    """Get applications over time for charts."""

    # Get date range
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)

    # Query jobs created in date range
    jobs = db.query(
        func.date(Job.created_at).label('date'),
        func.count(Job.id).label('count')
    ).filter(
        Job.user_id == user_id,
        Job.created_at >= start_date,
        Job.created_at <= end_date
    ).group_by(func.date(Job.created_at)).all()

    # Fill in missing dates with 0
    date_range = [(start_date + timedelta(days=i)).date() for i in range(days + 1)]
    jobs_dict = {job.date: job.count for job in jobs}

    data = [
        {
            "date": date.isoformat(),
            "count": jobs_dict.get(date, 0)
        }
        for date in date_range
    ]

    return {"data": data}


@router.get("/{user_id}/status-distribution")
def get_status_distribution(user_id: int, db: Session = Depends(get_db)):
    """Get distribution of job statuses for pie/donut charts."""

    status_counts = db.query(
        JobStatus.status,
        func.count(JobStatus.id)
    ).join(Job).filter(
        Job.user_id == user_id
    ).group_by(JobStatus.status).all()

    return {
        "data": [
            {
                "status": status.value,
                "count": count,
                "label": status.value.replace('_', ' ').title()
            }
            for status, count in status_counts
        ]
    }


@router.get("/{user_id}/platform-performance")
def get_platform_performance(user_id: int, db: Session = Depends(get_db)):
    """Get performance metrics by platform."""

    # Query jobs and their status grouped by source
    performance = db.query(
        Job.source,
        func.count(Job.id).label('total'),
        func.sum(case((JobStatus.status == JobStatusEnum.APPLIED, 1), else_=0)).label('applied'),
        func.sum(case((JobStatus.status == JobStatusEnum.FAILED, 1), else_=0)).label('failed')
    ).join(JobStatus).filter(
        Job.user_id == user_id
    ).group_by(Job.source).all()

    data = []
    for platform, total, applied, failed in performance:
        success_rate = (applied / total * 100) if total > 0 else 0
        data.append({
            "platform": platform,
            "total_jobs": total,
            "applied": applied or 0,
            "failed": failed or 0,
            "success_rate": round(success_rate, 1)
        })

    return {"data": data}


@router.get("/{user_id}/recent-activity")
def get_recent_activity(
    user_id: int,
    limit: int = 10,
    db: Session = Depends(get_db)
):
    """Get recent job application activity."""

    recent_jobs = db.query(Job).join(JobStatus).filter(
        Job.user_id == user_id
    ).order_by(Job.updated_at.desc()).limit(limit).all()

    activity = []
    for job in recent_jobs:
        activity.append({
            "id": job.id,
            "title": job.title,
            "company": job.company,
            "status": job.status.status.value if job.status else "unknown",
            "timestamp": job.updated_at.isoformat() if job.updated_at else None,
            "source": job.source
        })

    return {"activity": activity}


@router.get("/{user_id}/location-distribution")
def get_location_distribution(
    user_id: int,
    limit: int = 10,
    db: Session = Depends(get_db)
):
    """Get distribution of jobs by location."""

    locations = db.query(
        Job.location,
        func.count(Job.id).label('count')
    ).filter(
        Job.user_id == user_id,
        Job.location.isnot(None)
    ).group_by(Job.location).order_by(func.count(Job.id).desc()).limit(limit).all()

    return {
        "data": [
            {"location": loc or "Unknown", "count": count}
            for loc, count in locations
        ]
    }


@router.get("/{user_id}/salary-distribution")
def get_salary_distribution(user_id: int, db: Session = Depends(get_db)):
    """Get salary range distribution."""

    # Define salary buckets
    buckets = [
        (0, 50000, "< $50K"),
        (50000, 75000, "$50K - $75K"),
        (75000, 100000, "$75K - $100K"),
        (100000, 150000, "$100K - $150K"),
        (150000, 200000, "$150K - $200K"),
        (200000, float('inf'), "> $200K")
    ]

    # Count jobs in each bucket
    data = []
    for min_sal, max_sal, label in buckets:
        count = db.query(Job).filter(
            Job.user_id == user_id,
            Job.salary_min >= min_sal,
            Job.salary_min < max_sal
        ).count()

        if count > 0:
            data.append({
                "range": label,
                "count": count
            })

    return {"data": data}
