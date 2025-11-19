"""
Resume tailoring service using LLM to customize resumes for specific job descriptions.
"""
from typing import Dict, Optional
from app.services.llm import get_llm_router, Message, ModelQuality
from app.core.logging import get_logger

logger = get_logger(__name__)


class ResumeTailoringService:
    """
    Service for tailoring resumes to specific job descriptions using LLM.
    """

    def __init__(self):
        """Initialize the tailoring service."""
        self.llm_router = get_llm_router()

    async def analyze_job_description(
        self,
        job_description: str,
        quality: ModelQuality = ModelQuality.CHEAP,
    ) -> Dict[str, any]:
        """
        Analyze a job description to extract key requirements and skills.

        Args:
            job_description: The job description text
            quality: LLM quality to use

        Returns:
            Dictionary with extracted information:
            {
                "must_have_skills": [...],
                "nice_to_have_skills": [...],
                "key_responsibilities": [...],
                "experience_level": "...",
                "keywords": [...],
            }
        """
        prompt = f"""Analyze the following job description and extract key information in JSON format.

Job Description:
{job_description}

Please provide a JSON response with the following structure:
{{
    "must_have_skills": ["skill1", "skill2", ...],
    "nice_to_have_skills": ["skill1", "skill2", ...],
    "key_responsibilities": ["responsibility1", "responsibility2", ...],
    "experience_level": "entry/mid/senior/lead",
    "keywords": ["keyword1", "keyword2", ...],
    "company_culture_hints": ["hint1", "hint2", ...]
}}

Only return the JSON, no additional text."""

        try:
            response = await self.llm_router.complete(
                prompt=prompt,
                max_tokens=1000,
                temperature=0.3,  # Lower temperature for more consistent extraction
                quality=quality,
            )

            # Parse JSON response (in production, use proper JSON parsing with error handling)
            import json

            analysis = json.loads(response.content)
            logger.info("Job description analyzed successfully")
            return analysis

        except Exception as e:
            logger.error(f"Failed to analyze job description: {e}", exc_info=True)
            # Return a basic structure on failure
            return {
                "must_have_skills": [],
                "nice_to_have_skills": [],
                "key_responsibilities": [],
                "experience_level": "mid",
                "keywords": [],
                "company_culture_hints": [],
            }

    async def tailor_resume(
        self,
        resume_text: str,
        job_description: str,
        job_title: Optional[str] = None,
        company_name: Optional[str] = None,
        quality: ModelQuality = ModelQuality.CHEAP,
    ) -> Dict[str, str]:
        """
        Tailor a resume to match a specific job description.

        Args:
            resume_text: Original resume content
            job_description: Target job description
            job_title: Optional job title for context
            company_name: Optional company name for context
            quality: LLM quality to use

        Returns:
            Dictionary containing:
            {
                "tailored_resume": "...",
                "tailored_summary": "...",
                "changes_made": "...",
                "matching_score": "85%",
            }
        """
        context = ""
        if job_title:
            context += f"Job Title: {job_title}\n"
        if company_name:
            context += f"Company: {company_name}\n"

        prompt = f"""You are an expert resume writer. Tailor the following resume to better match the job description.

{context}

Job Description:
{job_description}

Original Resume:
{resume_text}

Please provide:
1. A tailored version of the resume that highlights relevant experience and skills
2. A compelling professional summary (2-3 sentences) customized for this role
3. A brief explanation of key changes made
4. An estimated matching score (0-100%)

Format your response as JSON:
{{
    "tailored_resume": "...",
    "tailored_summary": "...",
    "changes_made": "...",
    "matching_score": "85%"
}}

Guidelines:
- Keep all experience truthful (don't fabricate)
- Reorder or emphasize relevant experience
- Use keywords from the job description naturally
- Adjust bullet points to highlight relevant accomplishments
- Maintain professional tone
- Keep the same overall length

Only return the JSON, no additional text."""

        try:
            response = await self.llm_router.complete(
                prompt=prompt,
                max_tokens=3000,  # Resumes can be long
                temperature=0.5,  # Balanced creativity and consistency
                quality=quality,
            )

            import json

            result = json.loads(response.content)
            logger.info(
                "Resume tailored successfully",
                job_title=job_title,
                matching_score=result.get("matching_score"),
            )
            return result

        except Exception as e:
            logger.error(f"Failed to tailor resume: {e}", exc_info=True)
            return {
                "tailored_resume": resume_text,  # Return original on failure
                "tailored_summary": "Experienced professional seeking new opportunities.",
                "changes_made": "Failed to tailor resume",
                "matching_score": "N/A",
            }

    async def generate_cover_letter(
        self,
        resume_text: str,
        job_description: str,
        job_title: str,
        company_name: str,
        quality: ModelQuality = ModelQuality.CHEAP,
    ) -> str:
        """
        Generate a customized cover letter.

        Args:
            resume_text: Resume content
            job_description: Job description
            job_title: Job title
            company_name: Company name
            quality: LLM quality to use

        Returns:
            Generated cover letter text
        """
        prompt = f"""Write a compelling cover letter for the following position.

Job Title: {job_title}
Company: {company_name}

Job Description:
{job_description}

Candidate Resume:
{resume_text}

Write a professional cover letter (3-4 paragraphs) that:
- Shows genuine interest in the role and company
- Highlights 2-3 most relevant experiences/achievements
- Demonstrates understanding of the role requirements
- Maintains a professional yet personable tone
- Is concise and impactful

Return only the cover letter text, no JSON."""

        try:
            response = await self.llm_router.complete(
                prompt=prompt,
                max_tokens=800,
                temperature=0.7,
                quality=quality,
            )

            logger.info("Cover letter generated successfully", job_title=job_title, company=company_name)
            return response.content

        except Exception as e:
            logger.error(f"Failed to generate cover letter: {e}", exc_info=True)
            return f"Dear Hiring Manager,\n\nI am writing to express my interest in the {job_title} position at {company_name}.\n\nBest regards"

    async def suggest_profile_summary(
        self,
        resume_text: str,
        job_description: str,
        max_length: int = 200,
        quality: ModelQuality = ModelQuality.CHEAP,
    ) -> str:
        """
        Generate a short profile summary (for LinkedIn, job board profiles, etc.).

        Args:
            resume_text: Resume content
            job_description: Target job description
            max_length: Maximum character length
            quality: LLM quality to use

        Returns:
            Profile summary text
        """
        prompt = f"""Create a concise professional profile summary (max {max_length} characters) that would be suitable for a job application profile.

Target Job Description:
{job_description}

Candidate Resume:
{resume_text}

The summary should:
- Be written in first person
- Highlight most relevant skills and experience
- Include 1-2 key achievements
- Be engaging and professional
- Match the tone of the target job

Return only the profile summary text, no additional formatting."""

        try:
            response = await self.llm_router.complete(
                prompt=prompt,
                max_tokens=150,
                temperature=0.6,
                quality=quality,
            )

            summary = response.content.strip()
            # Truncate if too long
            if len(summary) > max_length:
                summary = summary[: max_length - 3] + "..."

            logger.info("Profile summary generated successfully")
            return summary

        except Exception as e:
            logger.error(f"Failed to generate profile summary: {e}", exc_info=True)
            return "Experienced professional seeking new opportunities."


# Global service instance
_tailoring_service = None


def get_tailoring_service() -> ResumeTailoringService:
    """Get or create global resume tailoring service instance."""
    global _tailoring_service
    if _tailoring_service is None:
        _tailoring_service = ResumeTailoringService()
    return _tailoring_service
