"""
LLM router for intelligent provider and model selection.
"""
from typing import Optional, List
from enum import Enum
from app.services.llm.base import BaseLLMClient, Message, LLMResponse
from app.services.llm.openai_client import OpenAIClient
from app.services.llm.anthropic_client import AnthropicClient
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class ModelQuality(str, Enum):
    """Model quality levels for routing."""

    CHEAP = "cheap"  # Cost-optimized models (gpt-4o-mini, Claude Haiku)
    STANDARD = "standard"  # Same as cheap for now
    PREMIUM = "premium"  # High-quality models (gpt-4o, Claude Sonnet)


class LLMRouter:
    """
    Router that selects the appropriate LLM provider and model based on requirements.
    Implements cost optimization by defaulting to cheaper models.
    """

    def __init__(self):
        """Initialize router with available clients."""
        self._clients = {}
        self._initialize_clients()

    def _initialize_clients(self):
        """Initialize LLM clients based on available API keys."""
        # Initialize OpenAI client
        if settings.OPENAI_API_KEY:
            try:
                self._clients["openai_cheap"] = OpenAIClient(model=settings.OPENAI_DEFAULT_MODEL)
                self._clients["openai_premium"] = OpenAIClient(model=settings.OPENAI_PREMIUM_MODEL)
                logger.info("OpenAI clients initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize OpenAI client: {e}")

        # Initialize Anthropic client
        if settings.ANTHROPIC_API_KEY:
            try:
                self._clients["anthropic_cheap"] = AnthropicClient(model=settings.ANTHROPIC_DEFAULT_MODEL)
                self._clients["anthropic_premium"] = AnthropicClient(model=settings.ANTHROPIC_PREMIUM_MODEL)
                logger.info("Anthropic clients initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize Anthropic client: {e}")

        if not self._clients:
            logger.error("No LLM clients available. Please configure API keys.")

    def get_client(
        self,
        quality: ModelQuality = ModelQuality.CHEAP,
        provider: Optional[str] = None,
    ) -> BaseLLMClient:
        """
        Get appropriate LLM client based on quality and provider preference.

        Args:
            quality: Desired model quality (cheap, standard, premium)
            provider: Preferred provider ("openai" or "anthropic")

        Returns:
            LLM client instance

        Raises:
            ValueError: If no suitable client is available
        """
        # Determine quality suffix
        quality_suffix = "premium" if quality == ModelQuality.PREMIUM else "cheap"

        # Determine provider
        if provider is None:
            provider = settings.DEFAULT_LLM_PROVIDER

        # Try to get the requested client
        client_key = f"{provider}_{quality_suffix}"
        if client_key in self._clients:
            return self._clients[client_key]

        # Fallback: try other provider
        alternate_provider = "anthropic" if provider == "openai" else "openai"
        alternate_key = f"{alternate_provider}_{quality_suffix}"
        if alternate_key in self._clients:
            logger.warning(f"Requested {client_key} not available, using {alternate_key}")
            return self._clients[alternate_key]

        # Fallback: try any cheap model
        for key in ["openai_cheap", "anthropic_cheap"]:
            if key in self._clients:
                logger.warning(f"Using fallback client: {key}")
                return self._clients[key]

        raise ValueError("No LLM clients available. Please configure API keys.")

    async def complete(
        self,
        prompt: str,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        quality: ModelQuality = ModelQuality.CHEAP,
        provider: Optional[str] = None,
        **kwargs,
    ) -> LLMResponse:
        """
        Simple completion with automatic client selection.

        Args:
            prompt: The prompt text
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            quality: Desired model quality
            provider: Preferred provider
            **kwargs: Additional parameters

        Returns:
            LLMResponse
        """
        client = self.get_client(quality=quality, provider=provider)
        return await client.complete(prompt, max_tokens, temperature, **kwargs)

    async def chat(
        self,
        messages: List[Message],
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        quality: ModelQuality = ModelQuality.CHEAP,
        provider: Optional[str] = None,
        **kwargs,
    ) -> LLMResponse:
        """
        Chat completion with automatic client selection.

        Args:
            messages: List of messages
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            quality: Desired model quality
            provider: Preferred provider
            **kwargs: Additional parameters

        Returns:
            LLMResponse
        """
        client = self.get_client(quality=quality, provider=provider)
        return await client.chat(messages, max_tokens, temperature, **kwargs)

    def estimate_cost(
        self,
        input_tokens: int,
        output_tokens: int,
        quality: ModelQuality = ModelQuality.CHEAP,
        provider: Optional[str] = None,
    ) -> float:
        """
        Estimate cost for a given token count.

        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            quality: Model quality
            provider: Provider preference

        Returns:
            Estimated cost in USD
        """
        client = self.get_client(quality=quality, provider=provider)
        return client.estimate_cost(input_tokens, output_tokens)


# Global router instance
_router = None


def get_llm_router() -> LLMRouter:
    """Get or create global LLM router instance."""
    global _router
    if _router is None:
        _router = LLMRouter()
    return _router
