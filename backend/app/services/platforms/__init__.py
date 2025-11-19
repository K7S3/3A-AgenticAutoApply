"""
Job platform scrapers package.
"""
from app.services.platforms.base_scraper import BaseJobBoardScraper, JobPosting, SearchPreferences
from app.services.platforms.linkedin_scraper import LinkedInScraper
from app.services.platforms.greenhouse_scraper import GreenhouseScraper

__all__ = [
    "BaseJobBoardScraper",
    "JobPosting",
    "SearchPreferences",
    "LinkedInScraper",
    "GreenhouseScraper",
]
