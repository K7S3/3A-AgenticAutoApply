"""
Greenhouse ATS job scraper implementation.

Greenhouse is an Applicant Tracking System used by many companies.
Each company has their own Greenhouse subdomain (e.g., company.greenhouse.io).
"""
from typing import List, Optional
import re
from app.services.platforms.base_scraper import BaseJobBoardScraper, JobPosting, SearchPreferences
from app.core.logging import get_logger

logger = get_logger(__name__)


class GreenhouseScraper(BaseJobBoardScraper):
    """
    Greenhouse ATS scraper.

    Greenhouse is more automation-friendly than LinkedIn.
    Many companies use it and it has a relatively consistent structure.
    """

    def __init__(self, headless: bool = True):
        """Initialize Greenhouse scraper."""
        super().__init__(headless=headless)

    async def login(self, username: str, password: str) -> bool:
        """
        Greenhouse doesn't require login for viewing jobs.
        Applications may require candidate accounts.

        Args:
            username: Not used
            password: Not used

        Returns:
            Always True
        """
        logger.info("Greenhouse doesn't require login for job viewing")
        return True

    async def search_jobs(self, preferences: SearchPreferences) -> List[JobPosting]:
        """
        Search jobs on Greenhouse boards.

        Note: This searches a specific company's Greenhouse board.
        In production, you'd want to:
        1. Maintain a list of companies using Greenhouse
        2. Search across multiple Greenhouse boards
        3. Use Google search to find Greenhouse job boards

        Args:
            preferences: Search preferences

        Returns:
            List of job postings
        """
        jobs = []

        # For MVP, we'll implement a method to parse a single Greenhouse board
        # In production, expand this to search multiple companies
        logger.info("Greenhouse search_jobs: Use parse_company_board for specific companies")

        return jobs

    async def parse_company_board(self, company_greenhouse_url: str) -> List[JobPosting]:
        """
        Parse all jobs from a company's Greenhouse board.

        Args:
            company_greenhouse_url: URL like "https://company.greenhouse.io/jobs"

        Returns:
            List of job postings
        """
        jobs = []

        try:
            page = await self.create_page()
            await page.goto(company_greenhouse_url)

            # Wait for job listings
            await page.wait_for_selector('.opening', timeout=10000)

            # Extract company name from URL
            company_match = re.search(r'https://([^.]+)\.greenhouse\.io', company_greenhouse_url)
            company_name = company_match.group(1) if company_match else "Unknown"

            # Get all job listings
            job_elements = await page.query_selector_all('.opening')

            logger.info(f"Found {len(job_elements)} jobs on Greenhouse board for {company_name}")

            for job_elem in job_elements:
                try:
                    # Extract job title
                    title_elem = await job_elem.query_selector('a')
                    if not title_elem:
                        continue

                    title = (await title_elem.text_content()).strip()
                    job_url = await title_elem.get_attribute('href')

                    # Make URL absolute if needed
                    if job_url.startswith('/'):
                        base_url = company_greenhouse_url.split('/jobs')[0]
                        job_url = f"{base_url}{job_url}"

                    # Extract location
                    location_elem = await job_elem.query_selector('.location')
                    location = (await location_elem.text_content()).strip() if location_elem else None

                    jobs.append(
                        JobPosting(
                            title=title,
                            company=company_name,
                            location=location,
                            job_url=job_url,
                            platform_type="greenhouse",
                            metadata={"source": "greenhouse_board"},
                        )
                    )

                except Exception as e:
                    logger.warning(f"Failed to parse Greenhouse job element: {e}")
                    continue

            await page.close()
            logger.info(f"Successfully extracted {len(jobs)} jobs from Greenhouse")

        except Exception as e:
            logger.error(f"Greenhouse board parsing failed: {e}", exc_info=True)

        return jobs

    async def parse_job_page(self, job_url: str) -> Optional[JobPosting]:
        """
        Parse a Greenhouse job posting page.

        Args:
            job_url: URL of the job

        Returns:
            JobPosting or None
        """
        try:
            page = await self.create_page()
            await page.goto(job_url)

            # Wait for job content
            await page.wait_for_selector('#main', timeout=10000)

            # Extract title
            title_elem = await page.query_selector('.app-title')
            title = (await title_elem.text_content()).strip() if title_elem else "Unknown"

            # Extract company (from URL or page)
            company_match = re.search(r'https://([^.]+)\.greenhouse\.io', job_url)
            company = company_match.group(1) if company_match else "Unknown"

            # Extract location
            location_elem = await page.query_selector('.location')
            location = (await location_elem.text_content()).strip() if location_elem else None

            # Extract job description
            desc_elem = await page.query_selector('#content')
            description = (await desc_elem.text_content()).strip() if desc_elem else None

            await page.close()

            return JobPosting(
                title=title,
                company=company,
                location=location,
                description=description,
                job_url=job_url,
                platform_type="greenhouse",
            )

        except Exception as e:
            logger.error(f"Failed to parse Greenhouse job page {job_url}: {e}", exc_info=True)
            return None

    def supports(self, url: str) -> bool:
        """Check if URL is a Greenhouse job."""
        return "greenhouse.io" in url

    def get_platform_name(self) -> str:
        """Get platform name."""
        return "greenhouse"
