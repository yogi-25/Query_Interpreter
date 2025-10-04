"""Configuration management using Pydantic Settings."""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # LLM Provider Configuration
    llm_provider: str = "openai"  # Options: openai, anthropic
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4"
    anthropic_api_key: Optional[str] = None
    anthropic_model: str = "claude-3-sonnet-20240229"

    # Database Configuration
    database_url: str = "sqlite:///./app.db"

    # API Configuration
    api_host: str = "0.0.0.0"
    api_port: int = 4100
    api_workers: int = 1

    # Confidence Thresholds
    ambiguity_threshold: float = 0.6  # Trigger clarification if confidence < threshold
    low_confidence_warning_threshold: float = 0.8  # Add warning if between 0.6-0.8

    # Logging Configuration
    log_level: str = "INFO"  # DEBUG, INFO, WARNING, ERROR
    log_format: str = "json"  # json or text

    # CORS Settings
    frontend_url: str = "http://localhost:4200"

    class Config:
        """Pydantic configuration."""
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()
