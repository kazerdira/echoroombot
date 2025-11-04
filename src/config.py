"""Configuration management using Pydantic settings."""
from typing import List, Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # Telegram Configuration
    telegram_bot_token: str
    telegram_payment_provider_token: Optional[str] = None
    
    # Database Configuration
    database_url: str
    database_pool_size: int = Field(default=20, ge=1, le=100)
    database_max_overflow: int = Field(default=10, ge=0, le=50)
    
    # Redis Configuration
    redis_url: str = "redis://localhost:6379/0"
    redis_cache_ttl: int = Field(default=3600, ge=60)
    
    # Application Configuration
    environment: str = Field(default="production", pattern="^(development|production|testing)$")
    debug: bool = False
    log_level: str = Field(default="INFO", pattern="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$")
    sentry_dsn: Optional[str] = None
    
    # Rate Limiting
    rate_limit_debates_per_day: int = Field(default=10, ge=1)
    rate_limit_submissions_per_day: int = Field(default=5, ge=1)
    rate_limit_window: int = Field(default=86400, ge=60)
    
    # Premium Configuration
    premium_price_usd: float = Field(default=2.99, ge=0.5, le=100.0)
    premium_currency: str = Field(default="USD", pattern="^[A-Z]{3}$")
    premium_subscription_days: int = Field(default=30, ge=1)
    
    # Moderation
    min_snippet_length: int = Field(default=20, ge=10)
    max_snippet_length: int = Field(default=500, ge=50, le=2000)
    moderation_votes_required: int = Field(default=3, ge=1)
    auto_approve_premium: bool = True
    
    # Scheduler
    daily_challenge_time: str = Field(default="09:00", pattern="^([0-1][0-9]|2[0-3]):[0-5][0-9]$")
    timezone: str = "UTC"
    
    # Security
    secret_key: str
    encrypt_user_data: bool = True
    
    # Monitoring
    prometheus_port: int = Field(default=9090, ge=1024, le=65535)
    enable_metrics: bool = True
    
    # Admin Users
    admin_user_ids: str = ""
    
    @field_validator("admin_user_ids")
    @classmethod
    def parse_admin_ids(cls, v: str) -> List[int]:
        """Parse comma-separated admin user IDs."""
        if not v:
            return []
        try:
            return [int(uid.strip()) for uid in v.split(",") if uid.strip()]
        except ValueError:
            raise ValueError("Admin user IDs must be comma-separated integers")
    
    @property
    def is_development(self) -> bool:
        """Check if running in development mode."""
        return self.environment == "development"
    
    @property
    def is_production(self) -> bool:
        """Check if running in production mode."""
        return self.environment == "production"


# Global settings instance
settings = Settings()
