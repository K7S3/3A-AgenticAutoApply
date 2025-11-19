"""
Resume API routes.
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
import os
import shutil
from app.db.session import get_db
from app.db.models import Resume
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


class ResumeCreate(BaseModel):
    """Resume creation schema."""

    name: str
    raw_text: Optional[str] = None


class ResumeResponse(BaseModel):
    """Resume response schema."""

    id: int
    user_id: int
    name: str
    file_path: Optional[str]
    file_type: Optional[str]
    is_default: bool

    class Config:
        from_attributes = True


@router.post("/upload")
async def upload_resume(
    user_id: int,
    name: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Upload a resume file."""
    # Create resume directory for user
    user_resume_dir = os.path.join(settings.RESUME_DIR, str(user_id))
    os.makedirs(user_resume_dir, exist_ok=True)

    # Save file
    file_path = os.path.join(user_resume_dir, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Extract file type
    file_type = file.filename.split(".")[-1] if "." in file.filename else "unknown"

    # TODO: Extract text from PDF/DOCX (use pypdf2, python-docx, etc.)
    raw_text = None

    # Create resume record
    resume = Resume(
        user_id=user_id,
        name=name,
        file_path=file_path,
        file_type=file_type,
        raw_text=raw_text,
    )

    db.add(resume)
    db.commit()
    db.refresh(resume)

    logger.info(f"Resume uploaded for user {user_id}: {name}")
    return ResumeResponse.model_validate(resume)


@router.get("/{resume_id}", response_model=ResumeResponse)
def get_resume(resume_id: int, db: Session = Depends(get_db)):
    """Get resume by ID."""
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    return resume


@router.get("/", response_model=list[ResumeResponse])
def list_resumes(user_id: int, db: Session = Depends(get_db)):
    """List resumes for a user."""
    resumes = db.query(Resume).filter(Resume.user_id == user_id).all()
    return resumes


@router.post("/{resume_id}/set-default")
def set_default_resume(resume_id: int, user_id: int, db: Session = Depends(get_db)):
    """Set a resume as default."""
    # Unset all defaults for user
    db.query(Resume).filter(Resume.user_id == user_id).update({"is_default": False})

    # Set this one as default
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == user_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    resume.is_default = True
    db.commit()

    return {"message": "Default resume updated"}
