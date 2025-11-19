"""
User API routes.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Optional, Dict
from app.db.session import get_db
from app.db.models import User
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


class UserCreate(BaseModel):
    """User creation schema."""

    email: EmailStr
    name: str
    phone: Optional[str] = None
    location: Optional[str] = None
    preferences: Optional[Dict] = None


class UserUpdate(BaseModel):
    """User update schema."""

    name: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    preferences: Optional[Dict] = None


class UserResponse(BaseModel):
    """User response schema."""

    id: int
    email: str
    name: str
    phone: Optional[str]
    location: Optional[str]
    preferences: Dict
    is_active: bool

    class Config:
        from_attributes = True


@router.post("/", response_model=UserResponse)
def create_user(user_data: UserCreate, db: Session = Depends(get_db)):
    """Create a new user."""
    # Check if user exists
    existing = db.query(User).filter(User.email == user_data.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="User with this email already exists")

    user = User(**user_data.model_dump())
    db.add(user)
    db.commit()
    db.refresh(user)

    logger.info(f"Created user: {user.email}")
    return user


@router.get("/{user_id}", response_model=UserResponse)
def get_user(user_id: int, db: Session = Depends(get_db)):
    """Get user by ID."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.put("/{user_id}", response_model=UserResponse)
def update_user(user_id: int, user_data: UserUpdate, db: Session = Depends(get_db)):
    """Update user."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    update_data = user_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(user, key, value)

    db.commit()
    db.refresh(user)

    logger.info(f"Updated user: {user.email}")
    return user


@router.get("/", response_model=list[UserResponse])
def list_users(db: Session = Depends(get_db)):
    """List all users (for MVP simplicity)."""
    users = db.query(User).all()
    return users
