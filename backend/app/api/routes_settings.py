"""
Settings API routes for managing API keys and application configuration.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, Dict, List
from datetime import datetime
from app.db.session import get_db
from app.db.models import User, JobBoardCredential
from app.core.security import get_credential_encryptor
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


class APIKeysUpdate(BaseModel):
    """API keys update schema."""
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None


class CredentialCreate(BaseModel):
    """Credential creation schema."""
    provider: str  # linkedin, indeed, greenhouse, etc.
    username: str
    password: str
    metadata: Optional[Dict] = None


class CredentialUpdate(BaseModel):
    """Credential update schema."""
    username: Optional[str] = None
    password: Optional[str] = None
    metadata: Optional[Dict] = None


class CredentialResponse(BaseModel):
    """Credential response schema (without password)."""
    id: int
    provider: str
    username: str
    is_active: bool
    last_verified_at: Optional[str]
    metadata: Dict

    class Config:
        from_attributes = True


@router.get("/{user_id}/api-keys")
def get_api_keys(user_id: int, db: Session = Depends(get_db)):
    """
    Get API key status (not the actual keys, just whether they're set).
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # In a real implementation, you'd store these encrypted in DB
    # For now, we just return placeholder status
    return {
        "openai_configured": False,  # Check if key exists in user's settings
        "anthropic_configured": False,
    }


@router.post("/{user_id}/api-keys")
def update_api_keys(
    user_id: int,
    api_keys: APIKeysUpdate,
    db: Session = Depends(get_db)
):
    """
    Update API keys for a user.
    Note: In production, these should be stored encrypted in user settings.
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Store encrypted API keys in user's profile_data
    if not user.profile_data:
        user.profile_data = {}

    encryptor = get_credential_encryptor()

    if api_keys.openai_api_key:
        user.profile_data["openai_api_key_encrypted"] = encryptor.encrypt(api_keys.openai_api_key).decode()

    if api_keys.anthropic_api_key:
        user.profile_data["anthropic_api_key_encrypted"] = encryptor.encrypt(api_keys.anthropic_api_key).decode()

    db.commit()
    logger.info(f"Updated API keys for user {user_id}")

    return {"message": "API keys updated successfully"}


@router.get("/{user_id}/credentials", response_model=List[CredentialResponse])
def list_credentials(user_id: int, db: Session = Depends(get_db)):
    """List all credentials for a user (without passwords)."""
    credentials = db.query(JobBoardCredential).filter(
        JobBoardCredential.user_id == user_id
    ).all()

    return credentials


@router.post("/{user_id}/credentials", response_model=CredentialResponse)
def create_credential(
    user_id: int,
    credential: CredentialCreate,
    db: Session = Depends(get_db)
):
    """Create a new credential for a job platform."""
    # Check if credential already exists for this provider
    existing = db.query(JobBoardCredential).filter(
        JobBoardCredential.user_id == user_id,
        JobBoardCredential.provider == credential.provider
    ).first()

    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Credential for {credential.provider} already exists. Use update instead."
        )

    # Encrypt password
    encryptor = get_credential_encryptor()
    encrypted_password = encryptor.encrypt(credential.password)

    # Create credential
    new_credential = JobBoardCredential(
        user_id=user_id,
        provider=credential.provider,
        username=credential.username,
        encrypted_password=encrypted_password,
        metadata=credential.metadata or {}
    )

    db.add(new_credential)
    db.commit()
    db.refresh(new_credential)

    logger.info(f"Created credential for {credential.provider} for user {user_id}")

    return new_credential


@router.put("/{user_id}/credentials/{credential_id}", response_model=CredentialResponse)
def update_credential(
    user_id: int,
    credential_id: int,
    credential_update: CredentialUpdate,
    db: Session = Depends(get_db)
):
    """Update an existing credential."""
    cred = db.query(JobBoardCredential).filter(
        JobBoardCredential.id == credential_id,
        JobBoardCredential.user_id == user_id
    ).first()

    if not cred:
        raise HTTPException(status_code=404, detail="Credential not found")

    # Update fields
    if credential_update.username:
        cred.username = credential_update.username

    if credential_update.password:
        encryptor = get_credential_encryptor()
        cred.encrypted_password = encryptor.encrypt(credential_update.password)

    if credential_update.metadata:
        cred.metadata = credential_update.metadata

    db.commit()
    db.refresh(cred)

    logger.info(f"Updated credential {credential_id} for user {user_id}")

    return cred


@router.delete("/{user_id}/credentials/{credential_id}")
def delete_credential(
    user_id: int,
    credential_id: int,
    db: Session = Depends(get_db)
):
    """Delete a credential."""
    cred = db.query(JobBoardCredential).filter(
        JobBoardCredential.id == credential_id,
        JobBoardCredential.user_id == user_id
    ).first()

    if not cred:
        raise HTTPException(status_code=404, detail="Credential not found")

    db.delete(cred)
    db.commit()

    logger.info(f"Deleted credential {credential_id} for user {user_id}")

    return {"message": "Credential deleted successfully"}


@router.post("/{user_id}/credentials/{credential_id}/test")
async def test_credential(
    user_id: int,
    credential_id: int,
    db: Session = Depends(get_db)
):
    """
    Test a credential by attempting to login to the platform.
    """
    cred = db.query(JobBoardCredential).filter(
        JobBoardCredential.id == credential_id,
        JobBoardCredential.user_id == user_id
    ).first()

    if not cred:
        raise HTTPException(status_code=404, detail="Credential not found")

    # Decrypt password
    encryptor = get_credential_encryptor()
    password = encryptor.decrypt(cred.encrypted_password)

    # Test login based on provider
    from app.services.platforms import LinkedInScraper, GreenhouseScraper
    from app.core.config import settings

    try:
        if cred.provider == "linkedin":
            async with LinkedInScraper(headless=settings.BROWSER_HEADLESS) as scraper:
                success = await scraper.login(cred.username, password)
                if success:
                    cred.last_verified_at = datetime.utcnow()
                    db.commit()
                    return {"success": True, "message": "Login successful"}
                else:
                    return {"success": False, "message": "Login failed"}

        elif cred.provider == "greenhouse":
            # Greenhouse doesn't require login for viewing
            return {"success": True, "message": "Greenhouse doesn't require authentication"}

        else:
            return {"success": False, "message": f"Testing not implemented for {cred.provider}"}

    except Exception as e:
        logger.error(f"Credential test failed: {e}", exc_info=True)
        return {"success": False, "message": str(e)}


@router.get("/platforms")
def list_platforms():
    """List all supported job platforms."""
    return {
        "platforms": [
            {
                "id": "linkedin",
                "name": "LinkedIn",
                "requires_auth": True,
                "supports_auto_apply": True,
                "status": "beta"
            },
            {
                "id": "greenhouse",
                "name": "Greenhouse",
                "requires_auth": False,
                "supports_auto_apply": True,
                "status": "stable"
            },
            {
                "id": "indeed",
                "name": "Indeed",
                "requires_auth": True,
                "supports_auto_apply": False,
                "status": "planned"
            },
            {
                "id": "workday",
                "name": "Workday",
                "requires_auth": False,
                "supports_auto_apply": False,
                "status": "planned"
            },
            {
                "id": "lever",
                "name": "Lever",
                "requires_auth": False,
                "supports_auto_apply": False,
                "status": "planned"
            }
        ]
    }
