"""
Job discovery service that orchestrates multiple scrapers and search methods.
"""
from typing import List, Dict, Optional
import asyncio
from datetime import datetime
from sqlalchemy.orm import Session
from app.services.platforms import LinkedInScraper, GreenhouseScraper, SearchPreferences, JobPosting
from app.db.models import Job, JobStatus, JobStatusEnum, User
from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)


class JobDiscoveryService:
    """
    Service for discovering jobs across multiple platforms.
    """

    def __init__(self):
        """Initialize discovery service."""
        self.scrapers = {
            "linkedin": LinkedInScraper,
            "greenhouse": GreenhouseScraper,
        }

    async def discover_jobs_for_user(
        self,
        user_id: int,
        db: Session,
        platforms: Optional[List[str]] = None,
    ) -> List[Job]:
        """
        Discover jobs for a user based on their preferences.

        Args:
            user_id: User ID
            db: Database session
            platforms: List of platforms to search (None = all)

        Returns:
            List of created Job records
        """
        # Get user and preferences
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            logger.error(f"User {user_id} not found")
            return []

        # Convert user preferences to SearchPreferences
        prefs_dict = user.preferences or {}
        search_prefs = SearchPreferences(
            keywords=prefs_dict.get("keywords", []),
            locations=prefs_dict.get("locations", []),
            roles=prefs_dict.get("roles", []),
            remote_preference=prefs_dict.get("remote_preference"),
            experience_level=prefs_dict.get("experience_level"),
            job_types=prefs_dict.get("job_types", ["full_time"]),
            salary_min=prefs_dict.get("salary_min"),
        )

        logger.info(f"Starting job discovery for user {user_id}", preferences=prefs_dict)

        # Determine which platforms to search
        if platforms is None:
            platforms = list(self.scrapers.keys())

        # Search each platform concurrently
        tasks = []
        for platform in platforms:
            if platform in self.scrapers:
                tasks.append(self._search_platform(platform, search_prefs, user_id, db))

        # Wait for all searches to complete
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Flatten results and filter out errors
        all_jobs = []
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Platform search failed: {result}")
            elif isinstance(result, list):
                all_jobs.extend(result)

        logger.info(f"Job discovery complete for user {user_id}. Found {len(all_jobs)} jobs.")

        return all_jobs

    async def _search_platform(
        self,
        platform: str,
        preferences: SearchPreferences,
        user_id: int,
        db: Session,
    ) -> List[Job]:
        """
        Search a single platform.

        Args:
            platform: Platform name
            preferences: Search preferences
            user_id: User ID
            db: Database session

        Returns:
            List of created Job records
        """
        jobs = []

        try:
            scraper_class = self.scrapers[platform]

            async with scraper_class(headless=settings.BROWSER_HEADLESS) as scraper:
                # Search for jobs
                postings = await scraper.search_jobs(preferences)

                logger.info(f"Found {len(postings)} jobs on {platform}")

                # Save to database
                for posting in postings:
                    # Check if job already exists (by URL)
                    existing = db.query(Job).filter(Job.job_url == posting.job_url).first()

                    if existing:
                        logger.debug(f"Job already exists: {posting.job_url}")
                        continue

                    # Create new job record
                    job = Job(
                        user_id=user_id,
                        title=posting.title,
                        company=posting.company,
                        location=posting.location,
                        job_url=posting.job_url,
                        description=posting.description,
                        salary_min=posting.salary_min,
                        salary_max=posting.salary_max,
                        source=platform,
                        platform_type=posting.platform_type,
                        discovered_at=datetime.utcnow(),
                        metadata=posting.metadata,
                    )

                    db.add(job)
                    db.flush()  # Get job ID

                    # Create initial status
                    status = JobStatus(job_id=job.id, status=JobStatusEnum.DISCOVERED)
                    db.add(status)

                    jobs.append(job)

                db.commit()
                logger.info(f"Saved {len(jobs)} new jobs from {platform}")

        except Exception as e:
            logger.error(f"Failed to search {platform}: {e}", exc_info=True)
            db.rollback()

        return jobs

    async def parse_job_from_url(
        self,
        job_url: str,
        user_id: int,
        db: Session,
    ) -> Optional[Job]:
        """
        Parse and save a single job from URL.

        Args:
            job_url: URL of the job
            user_id: User ID
            db: Database session

        Returns:
            Created Job record or None
        """
        # Determine which scraper to use
        scraper_class = None
        platform = None

        for name, scraper in self.scrapers.items():
            # Create temp instance to check support
            temp_scraper = scraper()
            if temp_scraper.supports(job_url):
                scraper_class = scraper
                platform = name
                break

        if not scraper_class:
            logger.warning(f"No scraper found for URL: {job_url}")
            return None

        try:
            async with scraper_class(headless=settings.BROWSER_HEADLESS) as scraper:
                posting = await scraper.parse_job_page(job_url)

                if not posting:
                    return None

                # Check if exists
                existing = db.query(Job).filter(Job.job_url == job_url).first()
                if existing:
                    return existing

                # Create job
                job = Job(
                    user_id=user_id,
                    title=posting.title,
                    company=posting.company,
                    location=posting.location,
                    job_url=posting.job_url,
                    description=posting.description,
                    source=platform,
                    platform_type=posting.platform_type,
                    discovered_at=datetime.utcnow(),
                )

                db.add(job)
                db.flush()

                # Create status
                status = JobStatus(job_id=job.id, status=JobStatusEnum.DISCOVERED)
                db.add(status)

                db.commit()
                logger.info(f"Saved job from URL: {job_url}")

                return job

        except Exception as e:
            logger.error(f"Failed to parse job from URL {job_url}: {e}", exc_info=True)
            db.rollback()
            return None


# Global service instance
_discovery_service = None


def get_discovery_service() -> JobDiscoveryService:
    """Get or create global job discovery service instance."""
    global _discovery_service
    if _discovery_service is None:
        _discovery_service = JobDiscoveryService()
    return _discovery_service
