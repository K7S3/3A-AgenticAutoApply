"""
Anthropic Claude LLM client implementation.
"""
from typing import Optional, List
from anthropic import AsyncAnthropic
from app.services.llm.base import BaseLLMClient, Message, LLMResponse
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class AnthropicClient(BaseLLMClient):
    """
    Anthropic Claude LLM client implementation.
    Uses Claude 3 Haiku by default for cost optimization.
    """

    # Pricing per 1M tokens (as of Jan 2024)
    PRICING = {
        "claude-3-haiku-20240307": {"input": 0.25, "output": 1.25},  # $0.25 / $1.25 per 1M tokens
        "claude-3-5-sonnet-20241022": {"input": 3.00, "output": 15.00},  # $3.00 / $15.00 per 1M tokens
        "claude-3-opus-20240229": {"input": 15.00, "output": 75.00},
    }

    def __init__(self, model: Optional[str] = None, api_key: Optional[str] = None):
        """
        Initialize Anthropic client.

        Args:
            model: Model name (defaults to settings.ANTHROPIC_DEFAULT_MODEL)
            api_key: API key (defaults to settings.ANTHROPIC_API_KEY)
        """
        self.model = model or settings.ANTHROPIC_DEFAULT_MODEL
        self.api_key = api_key or settings.ANTHROPIC_API_KEY

        if not self.api_key:
            raise ValueError("Anthropic API key not provided")

        self.client = AsyncAnthropic(api_key=self.api_key)
        logger.info(f"Initialized Anthropic client with model: {self.model}")

    async def complete(
        self,
        prompt: str,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        **kwargs,
    ) -> LLMResponse:
        """
        Simple completion.

        Args:
            prompt: The prompt text
            max_tokens: Maximum tokens to generate (required by Anthropic)
            temperature: Sampling temperature
            **kwargs: Additional Anthropic parameters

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
            **kwargs: Additional Anthropic parameters

        Returns:
            LLMResponse
        """
        try:
            # Anthropic requires max_tokens
            if max_tokens is None:
                max_tokens = 1024

            # Separate system messages from user/assistant messages
            system_message = None
            conversation_messages = []

            for msg in messages:
                if msg.role == "system":
                    system_message = msg.content
                else:
                    conversation_messages.append({"role": msg.role, "content": msg.content})

            # Build request parameters
            request_params = {
                "model": self.model,
                "messages": conversation_messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
                **kwargs,
            }

            if system_message:
                request_params["system"] = system_message

            # Make API call
            response = await self.client.messages.create(**request_params)

            # Extract response
            content = ""
            if response.content:
                # Anthropic returns a list of content blocks
                content = "".join([block.text for block in response.content if hasattr(block, "text")])

            usage = {
                "input_tokens": response.usage.input_tokens if response.usage else 0,
                "output_tokens": response.usage.output_tokens if response.usage else 0,
                "total_tokens": (
                    (response.usage.input_tokens + response.usage.output_tokens) if response.usage else 0
                ),
            }

            logger.debug(
                f"Anthropic API call successful",
                model=self.model,
                input_tokens=usage["input_tokens"],
                output_tokens=usage["output_tokens"],
            )

            return LLMResponse(
                content=content,
                model=self.model,
                usage=usage,
                finish_reason=response.stop_reason,
            )

        except Exception as e:
            logger.error(f"Anthropic API call failed: {str(e)}", exc_info=True)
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
        pricing = self.PRICING.get(self.model, self.PRICING["claude-3-haiku-20240307"])
        input_cost = (input_tokens / 1_000_000) * pricing["input"]
        output_cost = (output_tokens / 1_000_000) * pricing["output"]
        return input_cost + output_cost
