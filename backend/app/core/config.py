"""Application configuration using pydantic-settings."""
from functools import lru_cache
from typing import List
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://localhost/invoice_ingestion",
        description="Async database connection URL"
    )
    database_url_sync: str = Field(
        default="postgresql://localhost/invoice_ingestion",
        description="Sync database connection URL for Alembic"
    )

    # API Keys
    openai_api_key: str = Field(default="", description="OpenAI API key")
    anthropic_api_key: str = Field(default="", description="Anthropic API key")

    # AWS S3
    aws_access_key_id: str = Field(default="", description="AWS access key")
    aws_secret_access_key: str = Field(default="", description="AWS secret key")
    aws_region: str = Field(default="us-east-1", description="AWS region")
    s3_bucket_name: str = Field(default="invoice-ingestion-docs", description="S3 bucket for documents")

    # QuickBooks
    qb_client_id: str = Field(default="", description="QuickBooks OAuth client ID")
    qb_client_secret: str = Field(default="", description="QuickBooks OAuth client secret")
    qb_redirect_uri: str = Field(default="http://localhost:8000/api/v1/quickbooks/callback")

    # App Settings
    secret_key: str = Field(default="dev-secret-key-change-in-production")
    debug: bool = Field(default=False)
    cors_origins: List[str] = Field(default=["http://localhost:5173", "http://localhost:3000"])

    # Model Configuration
    default_extraction_models: List[str] = Field(
        default=["gpt-4-vision-preview", "claude-3-sonnet-20240229"]
    )
    model_timeout_seconds: int = Field(default=120)
    model_max_retries: int = Field(default=3)

    # Validation Thresholds
    auto_approve_confidence_threshold: float = Field(
        default=0.95,
        description="Minimum confidence for auto-approval"
    )
    duplicate_detection_days: int = Field(
        default=90,
        description="Lookback window for duplicate detection"
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            import json
            return json.loads(v)
        return v

    @field_validator("default_extraction_models", mode="before")
    @classmethod
    def parse_extraction_models(cls, v):
        if isinstance(v, str):
            import json
            return json.loads(v)
        return v


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
