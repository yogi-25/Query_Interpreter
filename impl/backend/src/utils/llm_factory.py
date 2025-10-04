"""Factory for creating LLM provider instances."""
from typing import Optional
from src.utils.llm_provider import ILLMProvider, OpenAIProvider, ClaudeProvider, MockLLMProvider
from src.utils.config import settings
from src.utils.logger import logger


def create_llm_provider(
    provider_name: Optional[str] = None,
    api_key: Optional[str] = None,
    model: Optional[str] = None
) -> ILLMProvider:
    """Factory method to create LLM provider based on configuration.
    
    Args:
        provider_name: Provider name (openai, anthropic, mock). If None, uses settings.llm_provider
        api_key: API key for provider. If None, uses settings
        model: Model name. If None, uses settings
        
    Returns:
        ILLMProvider: Configured LLM provider instance
        
    Raises:
        ValueError: If provider name is unknown or API key is missing
        
    Examples:
        >>> # Use settings from environment
        >>> provider = create_llm_provider()
        
        >>> # Explicitly specify provider
        >>> provider = create_llm_provider("openai", "sk-...", "gpt-4")
        
        >>> # Use mock provider for testing
        >>> provider = create_llm_provider("mock")
    """
    # Use settings if parameters not provided
    provider_name = provider_name or settings.llm_provider
    provider_name = provider_name.lower()
    
    logger.info(f"Creating LLM provider: {provider_name}")
    
    if provider_name == "openai":
        api_key = api_key or settings.openai_api_key
        if not api_key:
            raise ValueError(
                "OpenAI API key is required. Set OPENAI_API_KEY environment variable."
            )
        
        model = model or settings.openai_model
        return OpenAIProvider(api_key=api_key, model=model)
    
    elif provider_name == "anthropic":
        api_key = api_key or settings.anthropic_api_key
        if not api_key:
            raise ValueError(
                "Anthropic API key is required. Set ANTHROPIC_API_KEY environment variable."
            )
        
        model = model or settings.anthropic_model
        return ClaudeProvider(api_key=api_key, model=model)
    
    elif provider_name == "mock":
        logger.warning("Using mock LLM provider - for testing only!")
        return MockLLMProvider()
    
    else:
        raise ValueError(
            f"Unknown LLM provider: {provider_name}. "
            f"Supported providers: openai, anthropic, mock"
        )


def get_default_provider() -> ILLMProvider:
    """Get default LLM provider from settings.
    
    Returns:
        ILLMProvider: Default configured provider
        
    Raises:
        ValueError: If configuration is invalid
    """
    return create_llm_provider()
