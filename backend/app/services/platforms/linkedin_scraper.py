"""
LinkedIn job scraper implementation.

WARNING: LinkedIn has sophisticated bot detection and actively blocks automation.
This is a simplified implementation for educational purposes.
In production, consider:
1. Using LinkedIn's official API (if available for your use case)
2. Implementing CAPTCHA solving
3. Using residential proxies and browser fingerprinting
4. Respecting rate limits and ToS
"""
from typing import List, Optional
import asyncio
from app.services.platforms.base_scraper import BaseJobBoardScraper, JobPosting, SearchPreferences
from app.core.logging import get_logger

logger = get_logger(__name__)


class LinkedInScraper(BaseJobBoardScraper):
    """
    LinkedIn job scraper.

    NOTE: LinkedIn actively blocks automation. This implementation includes
    basic anti-detection measures but may still be blocked.
    """

    BASE_URL = "https://www.linkedin.com"
    JOBS_URL = "https://www.linkedin.com/jobs/search"

    def __init__(self, headless: bool = True):
        """Initialize LinkedIn scraper."""
        super().__init__(headless=headless)
        self.is_logged_in = False

    async def login(self, username: str, password: str) -> bool:
        """
        Login to LinkedIn.

        Args:
            username: LinkedIn email
            password: LinkedIn password

        Returns:
            True if successful
        """
        try:
            page = await self.create_page()
            await page.goto(f"{self.BASE_URL}/login")

            # Wait for login form
            await page.wait_for_selector('input[name="session_key"]', timeout=10000)

            # Fill credentials
            await page.fill('input[name="session_key"]', username)
            await page.fill('input[name="session_password"]', password)

            # Click login button
            await page.click('button[type="submit"]')

            # Wait for navigation
            await page.wait_for_load_state("networkidle")

            # Check if login successful
            # LinkedIn may show CAPTCHA or 2FA - handle basic case
            current_url = page.url
            if "/checkpoint/challenge" in current_url:
                logger.warning("LinkedIn CAPTCHA/2FA challenge detected. Manual intervention needed.")
                # In production, implement CAPTCHA solving or manual intervention UI
                await page.close()
                return False

            if "/feed" in current_url or "/jobs" in current_url:
                self.is_logged_in = True
                logger.info("LinkedIn login successful")
                await page.close()
                return True

            await page.close()
            return False

        except Exception as e:
            logger.error(f"LinkedIn login failed: {e}", exc_info=True)
            return False

    async def search_jobs(self, preferences: SearchPreferences) -> List[JobPosting]:
        """
        Search for jobs on LinkedIn.

        Args:
            preferences: Search preferences

        Returns:
            List of job postings
        """
        jobs = []

        try:
            page = await self.create_page()

            # Build search URL
            keywords = " ".join(preferences.keywords + preferences.roles)
            location = preferences.locations[0] if preferences.locations else ""

            search_params = {
                "keywords": keywords,
                "location": location,
            }

            # Add remote filter if specified
            if preferences.remote_preference == "remote_only":
                search_params["f_WT"] = "2"  # Remote jobs

            # Build URL
            query_string = "&".join([f"{k}={v}" for k, v in search_params.items() if v])
            url = f"{self.JOBS_URL}?{query_string}"

            logger.info(f"Searching LinkedIn jobs: {url}")
            await page.goto(url)

            # Wait for job listings to load
            await page.wait_for_selector('ul.jobs-search__results-list', timeout=15000)

            # Extract job cards
            job_cards = await page.query_selector_all('li.jobs-search-results__list-item')

            logger.info(f"Found {len(job_cards)} job cards on LinkedIn")

            for card in job_cards[:20]:  # Limit to first 20 for MVP
                try:
                    # Extract basic info from card
                    title_elem = await card.query_selector('.job-card-list__title')
                    company_elem = await card.query_selector('.job-card-container__company-name')
                    location_elem = await card.query_selector('.job-card-container__metadata-item')
                    link_elem = await card.query_selector('a.job-card-list__title')

                    if not all([title_elem, company_elem, link_elem]):
                        continue

                    title = (await title_elem.text_content()).strip()
                    company = (await company_elem.text_content()).strip()
                    location = (await location_elem.text_content()).strip() if location_elem else None
                    job_url = await link_elem.get_attribute('href')

                    # Clean URL (remove tracking params)
                    if '?' in job_url:
                        job_url = job_url.split('?')[0]

                    jobs.append(
                        JobPosting(
                            title=title,
                            company=company,
                            location=location,
                            job_url=job_url,
                            platform_type="linkedin",
                            metadata={"source": "linkedin_search"},
                        )
                    )

                except Exception as e:
                    logger.warning(f"Failed to parse LinkedIn job card: {e}")
                    continue

            await page.close()
            logger.info(f"Successfully extracted {len(jobs)} jobs from LinkedIn")

        except Exception as e:
            logger.error(f"LinkedIn job search failed: {e}", exc_info=True)

        return jobs

    async def parse_job_page(self, job_url: str) -> Optional[JobPosting]:
        """
        Parse a LinkedIn job posting page.

        Args:
            job_url: URL of the job

        Returns:
            JobPosting or None
        """
        try:
            page = await self.create_page()
            await page.goto(job_url)

            # Wait for job details
            await page.wait_for_selector('.jobs-box__html-content', timeout=10000)

            # Extract title
            title_elem = await page.query_selector('h1.jobs-unified-top-card__job-title')
            title = (await title_elem.text_content()).strip() if title_elem else "Unknown"

            # Extract company
            company_elem = await page.query_selector('a.jobs-unified-top-card__company-name')
            company = (await company_elem.text_content()).strip() if company_elem else "Unknown"

            # Extract location
            location_elem = await page.query_selector('.jobs-unified-top-card__bullet')
            location = (await location_elem.text_content()).strip() if location_elem else None

            # Extract description
            desc_elem = await page.query_selector('.jobs-box__html-content')
            description = (await desc_elem.text_content()).strip() if desc_elem else None

            await page.close()

            return JobPosting(
                title=title,
                company=company,
                location=location,
                description=description,
                job_url=job_url,
                platform_type="linkedin",
            )

        except Exception as e:
            logger.error(f"Failed to parse LinkedIn job page {job_url}: {e}", exc_info=True)
            return None

    def supports(self, url: str) -> bool:
        """Check if URL is a LinkedIn job."""
        return "linkedin.com/jobs" in url

    def get_platform_name(self) -> str:
        """Get platform name."""
        return "linkedin"
