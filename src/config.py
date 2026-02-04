"""
Configuration module for AWS Bedrock and database settings.

Follows the travel_agent pattern for configuration management.
"""

import os
from functools import lru_cache
from typing import Optional
import boto3
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    All settings can be configured via environment variables or .env file.
    """
    
    # AWS Bedrock Configuration
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_REGION: str = "us-east-1"
    AWS_PROFILE: Optional[str] = None
    
    # Model Configuration
    BEDROCK_MODEL_ID: str = "anthropic.claude-3-haiku-20240307-v1:0"
    
    # Database Configuration
    DATABASE_HOST: str = "localhost"
    DATABASE_PORT: int = 5432
    DATABASE_NAME: str = "help_desk"
    DATABASE_USER: str = "postgres"
    DATABASE_PASSWORD: str = ""
    
    # Optional: Full database URL (overrides individual settings)
    DATABASE_URL: Optional[str] = None
    
    @property
    def database_url(self) -> str:
        """
        Get the database URL, either from DATABASE_URL or constructed from parts.
        """
        if self.DATABASE_URL:
            return self.DATABASE_URL
        return (
            f"postgresql://{self.DATABASE_USER}:{self.DATABASE_PASSWORD}"
            f"@{self.DATABASE_HOST}:{self.DATABASE_PORT}/{self.DATABASE_NAME}"
        )
    
    # Override DATABASE_URL property to use constructed URL
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.DATABASE_URL:
            object.__setattr__(self, 'DATABASE_URL', self.database_url)
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "ignore"  # Ignore extra fields from .env


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached application settings.
    
    Uses lru_cache to ensure settings are only loaded once.
    
    Returns:
        Settings instance
    """
    return Settings()


# Global settings instance
settings = get_settings()


def get_bedrock_client():
    """
    Create and return an AWS Bedrock Runtime client.
    
    Uses credentials from environment variables, AWS profile, or default configuration.
    
    Returns:
        boto3 Bedrock Runtime client
    """
    # If AWS_PROFILE is set, use a session with that profile
    if settings.AWS_PROFILE:
        session = boto3.Session(profile_name=settings.AWS_PROFILE)
        return session.client(
            service_name="bedrock-runtime",
            region_name=settings.AWS_REGION,
        )
    
    # Build kwargs for boto3 client
    client_kwargs = {
        "service_name": "bedrock-runtime",
        "region_name": settings.AWS_REGION,
    }
    
    # Only add credentials if explicitly provided
    if settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY:
        client_kwargs["aws_access_key_id"] = settings.AWS_ACCESS_KEY_ID
        client_kwargs["aws_secret_access_key"] = settings.AWS_SECRET_ACCESS_KEY
    
    return boto3.client(**client_kwargs)


def get_bedrock_model_id() -> str:
    """
    Get the configured Bedrock model ID.
    
    Returns:
        The model ID string (e.g., 'anthropic.claude-3-haiku-20240307-v1:0')
    """
    return settings.BEDROCK_MODEL_ID
