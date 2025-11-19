"""
OpenAI LLM client implementation.
"""
from typing import Optional, List
from openai import AsyncOpenAI
from app.services.llm.base import BaseLLMClient, Message, LLMResponse
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class OpenAIClient(BaseLLMClient):
    """
    OpenAI LLM client implementation.
    Uses gpt-4o-mini by default for cost optimization.
    """

    # Pricing per 1M tokens (as of Jan 2024)
    PRICING = {
        "gpt-4o-mini": {"input": 0.150, "output": 0.600},  # $0.150 / $0.600 per 1M tokens
        "gpt-4o": {"input": 2.50, "output": 10.00},  # $2.50 / $10.00 per 1M tokens
        "gpt-4-turbo": {"input": 10.00, "output": 30.00},
    }

    def __init__(self, model: Optional[str] = None, api_key: Optional[str] = None):
        """
        Initialize OpenAI client.

        Args:
            model: Model name (defaults to settings.OPENAI_DEFAULT_MODEL)
            api_key: API key (defaults to settings.OPENAI_API_KEY)
        """
        self.model = model or settings.OPENAI_DEFAULT_MODEL
        self.api_key = api_key or settings.OPENAI_API_KEY

        if not self.api_key:
            raise ValueError("OpenAI API key not provided")

        self.client = AsyncOpenAI(api_key=self.api_key)
        logger.info(f"Initialized OpenAI client with model: {self.model}")

    async def complete(
        self,
        prompt: str,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        **kwargs,
    ) -> LLMResponse:
        """
        Simple completion using chat endpoint with system message.

        Args:
            prompt: The prompt text
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            **kwargs: Additional OpenAI parameters

        Returns:
            LLMResponse
        """
        messages = [Message(role="user", content=prompt)]
        return await self.chat(messages, max_tokens, temperature, **kwargs)

    async def chat(
        self,
        messages: List[Message],
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        **kwargs,
    ) -> LLMResponse:
        """
        Chat completion.

        Args:
            messages: List of messages
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            **kwargs: Additional OpenAI parameters

        Returns:
            LLMResponse
        """
        try:
            # Convert Message objects to OpenAI format
            openai_messages = [{"role": msg.role, "content": msg.content} for msg in messages]

            # Make API call
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=openai_messages,
                max_tokens=max_tokens,
                temperature=temperature,
                **kwargs,
            )

            # Extract response
            content = response.choices[0].message.content or ""
            usage = {
                "input_tokens": response.usage.prompt_tokens if response.usage else 0,
                "output_tokens": response.usage.completion_tokens if response.usage else 0,
                "total_tokens": response.usage.total_tokens if response.usage else 0,
            }

            logger.debug(
                f"OpenAI API call successful",
                model=self.model,
                input_tokens=usage["input_tokens"],
                output_tokens=usage["output_tokens"],
            )

            return LLMResponse(
                content=content,
                model=self.model,
                usage=usage,
                finish_reason=response.choices[0].finish_reason,
            )

        except Exception as e:
            logger.error(f"OpenAI API call failed: {str(e)}", exc_info=True)
            raise

    def get_model_name(self) -> str:
        """Get the model name."""
        return self.model

    def estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """
        Estimate cost in USD.

        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens

        Returns:
            Estimated cost in USD
        """
        pricing = self.PRICING.get(self.model, self.PRICING["gpt-4o-mini"])
        input_cost = (input_tokens / 1_000_000) * pricing["input"]
        output_cost = (output_tokens / 1_000_000) * pricing["output"]
        return input_cost + output_cost
