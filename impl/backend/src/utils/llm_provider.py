"""LLM provider interface and implementations."""
from abc import ABC, abstractmethod
from typing import Optional
import asyncio
from openai import AsyncOpenAI
from anthropic import AsyncAnthropic
from src.utils.logger import logger


class ILLMProvider(ABC):
    """Abstract interface for LLM providers."""

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 500
    ) -> str:
        """Generate text from prompt.
        
        Args:
            prompt: Input text prompt
            temperature: Sampling temperature (0.0-1.0)
            max_tokens: Maximum tokens in response
            
        Returns:
            Generated text response
            
        Raises:
            Exception: On API failures, rate limits, or invalid responses
        """
        pass


class OpenAIProvider(ILLMProvider):
    """OpenAI GPT-4 implementation."""

    def __init__(self, api_key: str, model: str = "gpt-4"):
        """Initialize OpenAI provider.
        
        Args:
            api_key: OpenAI API key
            model: Model name (default: gpt-4)
        """
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model
        logger.info(f"Initialized OpenAI provider with model: {model}")

    async def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 500
    ) -> str:
        """Generate text using OpenAI API.
        
        Args:
            prompt: Input text prompt
            temperature: Sampling temperature
            max_tokens: Maximum tokens in response
            
        Returns:
            Generated text response
            
        Raises:
            Exception: On API failures or errors
        """
        try:
            logger.debug(f"OpenAI generate called with prompt length: {len(prompt)}")
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            generated_text = response.choices[0].message.content
            logger.debug(f"OpenAI response length: {len(generated_text) if generated_text else 0}")
            
            return generated_text or ""
            
        except Exception as e:
            logger.error(f"OpenAI API error: {str(e)}", extra_fields={"error_type": type(e).__name__})
            raise Exception(f"OpenAI API failure: {str(e)}") from e


class ClaudeProvider(ILLMProvider):
    """Anthropic Claude implementation."""

    def __init__(self, api_key: str, model: str = "claude-3-sonnet-20240229"):
        """Initialize Claude provider.
        
        Args:
            api_key: Anthropic API key
            model: Model name (default: claude-3-sonnet-20240229)
        """
        self.client = AsyncAnthropic(api_key=api_key)
        self.model = model
        logger.info(f"Initialized Claude provider with model: {model}")

    async def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 500
    ) -> str:
        """Generate text using Anthropic API.
        
        Args:
            prompt: Input text prompt
            temperature: Sampling temperature
            max_tokens: Maximum tokens in response
            
        Returns:
            Generated text response
            
        Raises:
            Exception: On API failures or errors
        """
        try:
            logger.debug(f"Claude generate called with prompt length: {len(prompt)}")
            
            response = await self.client.messages.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            # Claude returns content as a list of blocks
            generated_text = response.content[0].text if response.content else ""
            logger.debug(f"Claude response length: {len(generated_text)}")
            
            return generated_text
            
        except Exception as e:
            logger.error(f"Claude API error: {str(e)}", extra_fields={"error_type": type(e).__name__})
            raise Exception(f"Anthropic API failure: {str(e)}") from e


class MockLLMProvider(ILLMProvider):
    """Mock LLM provider for testing."""

    def __init__(self, mock_response: str = "Mock LLM response"):
        """Initialize mock provider.
        
        Args:
            mock_response: Response to return for all prompts
        """
        self.mock_response = mock_response
        logger.info("Initialized Mock LLM provider")

    async def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 500
    ) -> str:
        """Return mock response.
        
        Args:
            prompt: Input text prompt (ignored)
            temperature: Sampling temperature (ignored)
            max_tokens: Maximum tokens (ignored)
            
        Returns:
            Mock response
        """
        logger.debug("Mock LLM generate called")
        # Simulate async operation
        await asyncio.sleep(0.1)
        return self.mock_response
