"""
Application configuration using pydantic settings.
All settings are loaded from environment variables.
"""
from pydantic_settings import BaseSettings
from typing import Optional
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    APP_NAME: str = "3A - AgenticAutoApply"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"

    # API
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_PREFIX: str = "/api/v1"
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    # Database
    DATABASE_URL: str = "postgresql://3a_user:3a_password@db:5432/3a_db"
    DB_ECHO: bool = False  # Set to True to log SQL queries

    # Redis
    REDIS_URL: str = "redis://redis:6379/0"
    CELERY_BROKER_URL: str = "redis://redis:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://redis:6379/0"

    # Security
    SECRET_KEY: str = "change-this-to-a-secure-random-key-in-production"
    CREDENTIALS_SECRET_KEY: str = "change-this-for-credential-encryption"  # Fernet key for encrypting passwords

    # LLM APIs
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None

    # LLM Model Configuration
    DEFAULT_LLM_PROVIDER: str = "openai"  # "openai" or "anthropic"
    OPENAI_DEFAULT_MODEL: str = "gpt-4o-mini"  # Cost-optimized model
    ANTHROPIC_DEFAULT_MODEL: str = "claude-3-haiku-20240307"  # Cost-optimized model
    OPENAI_PREMIUM_MODEL: str = "gpt-4o"  # For complex tasks
    ANTHROPIC_PREMIUM_MODEL: str = "claude-3-5-sonnet-20241022"  # For complex tasks

    # File Storage
    UPLOAD_DIR: str = "/app/data/uploads"
    RESUME_DIR: str = "/app/data/resumes"
    SCREENSHOT_DIR: str = "/app/data/screenshots"
    LOG_DIR: str = "/app/data/logs"

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"  # "json" or "text"

    # Playwright/Browser Automation
    BROWSER_HEADLESS: bool = True
    BROWSER_TIMEOUT: int = 30000  # 30 seconds
    PAGE_LOAD_TIMEOUT: int = 60000  # 60 seconds

    # Rate Limiting
    RATE_LIMIT_PER_DOMAIN: int = 5  # Max concurrent requests per domain
    REQUEST_DELAY_MS: int = 1000  # Delay between requests to same domain

    # Job Discovery
    MAX_JOBS_PER_SEARCH: int = 50
    DISCOVERY_CONCURRENCY: int = 5  # Number of concurrent discovery tasks

    # Auto-Apply
    MAX_APPLY_RETRIES: int = 3
    APPLY_CONCURRENCY: int = 3  # Number of concurrent auto-apply tasks
    SCREENSHOT_ON_ERROR: bool = True
    SCREENSHOT_ON_SUCCESS: bool = True

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Global settings instance
settings = get_settings()
