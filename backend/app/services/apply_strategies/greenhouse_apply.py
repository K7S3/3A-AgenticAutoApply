"""
Greenhouse auto-apply strategy implementation.
"""
import asyncio
from typing import Dict, Optional
from playwright.async_api import Page
from app.services.apply_strategies.base_apply import BaseApplyStrategy, ApplicationResult
from app.db.models import Job, User, Resume


class GreenhouseApplyStrategy(BaseApplyStrategy):
    """
    Auto-apply strategy for Greenhouse ATS.
    """

    def supports(self, job: Job) -> bool:
        """Check if job is on Greenhouse."""
        return job.platform_type == "greenhouse" or "greenhouse.io" in (job.job_url or "")

    async def auto_apply(
        self,
        page: Page,
        job: Job,
        user: User,
        resume: Resume,
        credentials: Optional[Dict[str, str]] = None,
    ) -> ApplicationResult:
        """
        Auto-apply to a Greenhouse job.

        Args:
            page: Playwright page
            job: Job to apply to
            user: User applying
            resume: Resume to use
            credentials: Not typically needed for Greenhouse

        Returns:
            ApplicationResult
        """
        screenshots = []

        try:
            # Navigate to job URL
            self.logger.info(f"Navigating to Greenhouse job: {job.job_url}")
            await page.goto(job.job_url, wait_until="networkidle")

            # Take initial screenshot
            screenshot_path = await self.take_screenshot(page, "initial", job.id)
            if screenshot_path:
                screenshots.append(screenshot_path)

            # Click "Apply for this job" button
            apply_clicked = await self.click_button_smart(
                page,
                selectors=['#apply_button', 'a.app-link', 'a:has-text("Apply")'],
                text_contains=None,
            )

            if not apply_clicked:
                return ApplicationResult(
                    success=False,
                    message="Could not find Apply button",
                    error_type="ElementNotFound",
                    screenshots=screenshots,
                )

            # Wait for application form to load
            await page.wait_for_load_state("networkidle")
            await asyncio.sleep(1)  # Give form time to render

            # Take form screenshot
            screenshot_path = await self.take_screenshot(page, "form_loaded", job.id)
            if screenshot_path:
                screenshots.append(screenshot_path)

            # Fill basic fields
            await self._fill_basic_info(page, user)

            # Handle resume upload
            resume_uploaded = await self._upload_resume(page, resume)
            if not resume_uploaded:
                self.logger.warning("Resume upload failed or not found")

            # Fill additional questions
            await self._fill_additional_questions(page, job, user, resume)

            # Take pre-submit screenshot
            screenshot_path = await self.take_screenshot(page, "pre_submit", job.id)
            if screenshot_path:
                screenshots.append(screenshot_path)

            # Submit application
            # NOTE: For safety, you might want to add a manual approval step here
            submit_clicked = await self.click_button_smart(
                page,
                selectors=['input[type="submit"]', 'button[type="submit"]', 'button:has-text("Submit")'],
            )

            if not submit_clicked:
                return ApplicationResult(
                    success=False,
                    message="Could not find Submit button",
                    error_type="ElementNotFound",
                    screenshots=screenshots,
                )

            # Wait for confirmation
            await page.wait_for_load_state("networkidle")
            await asyncio.sleep(2)

            # Take final screenshot
            screenshot_path = await self.take_screenshot(page, "submitted", job.id)
            if screenshot_path:
                screenshots.append(screenshot_path)

            # Check for success indicators
            success_indicators = [
                "Thank you for your application",
                "Application submitted",
                "We've received your application",
            ]

            page_content = await page.content()
            is_success = any(indicator.lower() in page_content.lower() for indicator in success_indicators)

            if is_success:
                return ApplicationResult(
                    success=True,
                    message="Application submitted successfully",
                    screenshots=screenshots,
                )
            else:
                return ApplicationResult(
                    success=False,
                    message="Application may not have been submitted (no confirmation found)",
                    error_type="NoConfirmation",
                    screenshots=screenshots,
                )

        except Exception as e:
            self.logger.error(f"Greenhouse auto-apply failed: {e}", exc_info=True)

            # Take error screenshot
            try:
                screenshot_path = await self.take_screenshot(page, "error", job.id)
                if screenshot_path:
                    screenshots.append(screenshot_path)
            except:
                pass

            return ApplicationResult(
                success=False,
                message=f"Auto-apply failed: {str(e)}",
                error_type=type(e).__name__,
                screenshots=screenshots,
            )

    async def _fill_basic_info(self, page: Page, user: User) -> None:
        """Fill basic contact information fields."""
        self.logger.info("Filling basic information")

        # Common Greenhouse field IDs/names
        fields_map = {
            "first_name": user.name.split()[0] if user.name else "",
            "last_name": " ".join(user.name.split()[1:]) if user.name and len(user.name.split()) > 1 else "",
            "email": user.email or "",
            "phone": user.phone or "",
        }

        for field_name, value in fields_map.items():
            if not value:
                continue

            # Try multiple selector patterns
            selectors = [
                f'input[name="{field_name}"]',
                f'input[id*="{field_name}"]',
                f'input[placeholder*="{field_name.replace("_", " ").title()}"]',
            ]

            for selector in selectors:
                try:
                    element = await page.query_selector(selector)
                    if element:
                        await element.fill(value)
                        self.logger.debug(f"Filled {field_name}")
                        break
                except:
                    continue

    async def _upload_resume(self, page: Page, resume: Resume) -> bool:
        """Upload resume file."""
        if not resume.file_path:
            self.logger.warning("No resume file path available")
            return False

        try:
            # Find file input
            file_input = await page.query_selector('input[type="file"]')

            if file_input:
                await file_input.set_input_files(resume.file_path)
                self.logger.info("Resume uploaded successfully")
                await asyncio.sleep(1)  # Wait for upload
                return True

        except Exception as e:
            self.logger.error(f"Resume upload failed: {e}")

        return False

    async def _fill_additional_questions(
        self,
        page: Page,
        job: Job,
        user: User,
        resume: Resume,
    ) -> None:
        """Fill additional application questions."""
        self.logger.info("Processing additional questions")

        try:
            # Find all question containers
            # Greenhouse typically uses specific selectors for custom questions
            question_fields = await page.query_selector_all('input[type="text"]:not([name*="name"]):not([name*="email"]):not([name*="phone"])')

            for field in question_fields:
                # Get the label/question text
                field_id = await field.get_attribute("id")
                label = None

                if field_id:
                    label_elem = await page.query_selector(f'label[for="{field_id}"]')
                    if label_elem:
                        label = await label_elem.text_content()

                if label:
                    question = label.strip()
                    self.logger.debug(f"Found question: {question}")

                    # Use LLM to answer
                    answer = await self.answer_question_with_llm(question, job, user, resume)

                    # Fill the field
                    await field.fill(answer)
                    await asyncio.sleep(0.5)  # Slight delay between fields

            # Handle select dropdowns
            select_fields = await page.query_selector_all('select')
            for select in select_fields:
                # For MVP, select the first reasonable option (not empty)
                options = await select.query_selector_all('option')
                if len(options) > 1:
                    # Skip first option (usually placeholder)
                    await select.select_option(index=1)

        except Exception as e:
            self.logger.error(f"Failed to fill additional questions: {e}")
