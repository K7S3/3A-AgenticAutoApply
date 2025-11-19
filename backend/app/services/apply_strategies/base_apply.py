"""
Base auto-apply strategy interface.
"""
from abc import ABC, abstractmethod
from typing import Dict, Optional
from playwright.async_api import Page
from app.db.models import Job, User, Resume
from app.services.llm import LLMRouter
from app.core.logging import get_logger

logger = get_logger(__name__)


class ApplicationResult:
    """Result of an auto-apply attempt."""

    def __init__(
        self,
        success: bool,
        message: str,
        error_type: Optional[str] = None,
        screenshots: Optional[list] = None,
        metadata: Optional[Dict] = None,
    ):
        self.success = success
        self.message = message
        self.error_type = error_type
        self.screenshots = screenshots or []
        self.metadata = metadata or {}


class BaseApplyStrategy(ABC):
    """
    Abstract base class for platform-specific auto-apply strategies.
    """

    def __init__(self, llm_router: LLMRouter):
        """
        Initialize apply strategy.

        Args:
            llm_router: LLM router for answering questions
        """
        self.llm_router = llm_router
        self.logger = get_logger(self.__class__.__name__)

    @abstractmethod
    def supports(self, job: Job) -> bool:
        """
        Check if this strategy supports the given job.

        Args:
            job: Job record

        Returns:
            True if this strategy can handle the job
        """
        pass

    @abstractmethod
    async def auto_apply(
        self,
        page: Page,
        job: Job,
        user: User,
        resume: Resume,
        credentials: Optional[Dict[str, str]] = None,
    ) -> ApplicationResult:
        """
        Automatically apply to a job.

        Args:
            page: Playwright page object
            job: Job to apply to
            user: User applying
            resume: Resume to use
            credentials: Login credentials if needed

        Returns:
            ApplicationResult
        """
        pass

    async def take_screenshot(self, page: Page, name: str, job_id: int) -> Optional[str]:
        """
        Take a screenshot and save it.

        Args:
            page: Playwright page
            name: Screenshot name/stage
            job_id: Job ID

        Returns:
            Path to screenshot file or None
        """
        try:
            from app.core.config import settings
            import os
            from datetime import datetime

            # Create screenshots directory if needed
            screenshot_dir = os.path.join(settings.SCREENSHOT_DIR, str(job_id))
            os.makedirs(screenshot_dir, exist_ok=True)

            # Generate filename
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            filename = f"{name}_{timestamp}.png"
            filepath = os.path.join(screenshot_dir, filename)

            # Take screenshot
            await page.screenshot(path=filepath, full_page=True)
            self.logger.info(f"Screenshot saved: {filepath}")

            return filepath

        except Exception as e:
            self.logger.error(f"Failed to take screenshot: {e}")
            return None

    async def answer_question_with_llm(
        self,
        question: str,
        job: Job,
        user: User,
        resume: Resume,
        context: Optional[Dict] = None,
    ) -> str:
        """
        Use LLM to answer an application question.

        Args:
            question: The question text
            job: Job being applied to
            user: User applying
            resume: User's resume
            context: Additional context

        Returns:
            Generated answer
        """
        try:
            from app.services.llm import Message, ModelQuality

            prompt = f"""You are helping a job candidate answer an application question.

Job Title: {job.title}
Company: {job.company}

Job Description:
{job.description or 'N/A'}

Candidate Resume:
{resume.raw_text or 'N/A'}

Application Question:
{question}

Please provide a concise, professional answer (1-3 sentences maximum) that:
1. Is truthful based on the candidate's experience
2. Highlights relevant skills/experience
3. Matches the job requirements
4. Is professional and engaging

Return only the answer, no additional text."""

            response = await self.llm_router.complete(
                prompt=prompt,
                max_tokens=200,
                temperature=0.7,
                quality=ModelQuality.CHEAP,
            )

            answer = response.content.strip()
            self.logger.info(f"Generated answer for question: {question[:50]}...")

            return answer

        except Exception as e:
            self.logger.error(f"Failed to generate answer: {e}")
            return "Yes, I am interested in this position."  # Safe fallback

    async def fill_field_smart(
        self,
        page: Page,
        selector: str,
        value: str,
        field_type: str = "input",
    ) -> bool:
        """
        Smart field filling with error handling.

        Args:
            page: Playwright page
            selector: CSS selector
            value: Value to fill
            field_type: Type of field (input, select, textarea)

        Returns:
            True if successful
        """
        try:
            element = await page.wait_for_selector(selector, timeout=5000)

            if field_type == "input" or field_type == "textarea":
                await element.fill(value)
            elif field_type == "select":
                await element.select_option(value)

            self.logger.debug(f"Filled field {selector} with value")
            return True

        except Exception as e:
            self.logger.warning(f"Failed to fill field {selector}: {e}")
            return False

    async def click_button_smart(
        self,
        page: Page,
        selectors: list,
        text_contains: Optional[str] = None,
    ) -> bool:
        """
        Smart button clicking with multiple selector attempts.

        Args:
            page: Playwright page
            selectors: List of CSS selectors to try
            text_contains: Optional text the button should contain

        Returns:
            True if successful
        """
        for selector in selectors:
            try:
                if text_contains:
                    button = await page.wait_for_selector(
                        f"{selector}:has-text('{text_contains}')",
                        timeout=3000,
                    )
                else:
                    button = await page.wait_for_selector(selector, timeout=3000)

                if button:
                    await button.click()
                    self.logger.debug(f"Clicked button: {selector}")
                    return True

            except Exception:
                continue

        self.logger.warning(f"Failed to click button with selectors: {selectors}")
        return False
