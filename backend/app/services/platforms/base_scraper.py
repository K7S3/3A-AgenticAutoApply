"""
Base scraper interface for job board platforms.
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from pydantic import BaseModel
from playwright.async_api import async_playwright, Browser, Page
from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)


class JobPosting(BaseModel):
    """Standard job posting format."""

    title: str
    company: str
    location: Optional[str] = None
    description: Optional[str] = None
    job_url: str
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    salary_currency: str = "USD"
    platform_type: Optional[str] = None
    metadata: Dict = {}


class SearchPreferences(BaseModel):
    """Search preferences for job discovery."""

    keywords: List[str] = []
    locations: List[str] = []
    roles: List[str] = []
    remote_preference: Optional[str] = None  # "remote_only", "hybrid", "on_site", "any"
    experience_level: Optional[str] = None  # "entry", "mid", "senior", "lead"
    job_types: List[str] = ["full_time"]
    salary_min: Optional[int] = None


class BaseJobBoardScraper(ABC):
    """
    Abstract base class for job board scrapers.
    All platform-specific scrapers must inherit from this class.
    """

    def __init__(self, headless: bool = True):
        """
        Initialize scraper.

        Args:
            headless: Whether to run browser in headless mode
        """
        self.headless = headless
        self.browser: Optional[Browser] = None
        self.playwright = None

    async def __aenter__(self):
        """Async context manager entry."""
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()

    async def start(self):
        """Initialize Playwright and browser."""
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=self.headless,
            args=["--disable-blink-features=AutomationControlled"],  # Anti-detection
        )
        logger.info(f"{self.__class__.__name__} started")

    async def close(self):
        """Close browser and Playwright."""
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        logger.info(f"{self.__class__.__name__} closed")

    async def create_page(self) -> Page:
        """
        Create a new browser page with anti-detection measures.

        Returns:
            Playwright Page object
        """
        if not self.browser:
            raise RuntimeError("Browser not started. Call start() first.")

        page = await self.browser.new_page()

        # Set user agent to look like a real browser
        await page.set_extra_http_headers(
            {
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            }
        )

        # Set reasonable timeouts
        page.set_default_timeout(settings.PAGE_LOAD_TIMEOUT)

        return page

    @abstractmethod
    async def login(self, username: str, password: str) -> bool:
        """
        Log into the platform.

        Args:
            username: Username or email
            password: Password

        Returns:
            True if login successful, False otherwise
        """
        pass

    @abstractmethod
    async def search_jobs(self, preferences: SearchPreferences) -> List[JobPosting]:
        """
        Search for jobs based on preferences.

        Args:
            preferences: Search preferences

        Returns:
            List of job postings
        """
        pass

    @abstractmethod
    async def parse_job_page(self, job_url: str) -> Optional[JobPosting]:
        """
        Parse a single job posting page.

        Args:
            job_url: URL of the job posting

        Returns:
            JobPosting object or None if parsing failed
        """
        pass

    @abstractmethod
    def supports(self, url: str) -> bool:
        """
        Check if this scraper supports the given URL.

        Args:
            url: Job URL to check

        Returns:
            True if this scraper can handle the URL
        """
        pass

    @abstractmethod
    def get_platform_name(self) -> str:
        """
        Get the name of this platform.

        Returns:
            Platform name (e.g., "linkedin", "greenhouse")
        """
        pass
