"""
Application configuration management using Pydantic Settings.

This module handles all configuration settings for the FastAPI backend,
including database connections, security settings, API configuration,
and performance parameters.
"""

import os
from functools import lru_cache
from typing import List, Optional

from pydantic import Field, validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    All settings can be overridden using environment variables.
    For example, DATABASE_NAME can be set via the DATABASE_NAME env var.
    """
    
    # Project Information
    PROJECT_NAME: str = Field(
        default="AI-Based Confined Space Entry Clearance System",
        description="Name of the project"
    )
    VERSION: str = Field(default="1.0.0", description="Application version")
    DESCRIPTION: str = Field(
        default="Safety-critical IoT system for confined space entry assessment",
        description="Project description"
    )
    ENVIRONMENT: str = Field(default="development", description="Environment name")
    
    # API Configuration
    API_V1_PREFIX: str = Field(default="/api/v1", description="API v1 prefix")
    
    # Database Configuration
    MONGODB_URL: str = Field(
        default="mongodb://localhost:27017",
        description="MongoDB connection URL"
    )
    DATABASE_NAME: str = Field(
        default="confined_space_db",
        description="MongoDB database name"
    )
    DATABASE_TIMEOUT_MS: int = Field(
        default=5000,
        description="Database connection timeout in milliseconds"
    )
    
    # Security Configuration
    SECRET_KEY: str = Field(
        default="your-super-secret-key-change-this-in-production",
        description="Secret key for JWT token generation"
    )
    ALGORITHM: str = Field(default="HS256", description="JWT algorithm")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=30,
        description="Access token expiration time in minutes"
    )
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(
        default=7,
        description="Refresh token expiration time in days"
    )
    
    # CORS Configuration
    CORS_ORIGINS: List[str] = Field(
        default=["http://localhost:3000", "https://yourdomain.com"],
        description="Allowed CORS origins"
    )
    CORS_ALLOW_CREDENTIALS: bool = Field(
        default=True,
        description="Allow credentials in CORS requests"
    )
    CORS_ALLOW_METHODS: List[str] = Field(
        default=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        description="Allowed HTTP methods for CORS"
    )
    CORS_ALLOW_HEADERS: List[str] = Field(
        default=["*"],
        description="Allowed headers for CORS"
    )
    
    # ML Model Configuration
    MODEL_CONFIDENCE_THRESHOLD: float = Field(
        default=0.9,
        description="Minimum confidence threshold for ML predictions"
    )
    RISK_SCORE_THRESHOLDS_LOW: int = Field(
        default=30,
        description="Risk score threshold for low risk (ALLOWED)"
    )
    RISK_SCORE_THRESHOLDS_MEDIUM: int = Field(
        default=70,
        description="Risk score threshold for medium risk (CAUTION)"
    )
    MODEL_UPDATE_INTERVAL_HOURS: int = Field(
        default=24,
        description="Interval for ML model updates in hours"
    )
    
    # Performance Configuration
    MAX_PROCESSING_TIME_MS: int = Field(
        default=1000,
        description="Maximum processing time for risk assessment in milliseconds"
    )
    DATABASE_QUERY_TIMEOUT_MS: int = Field(
        default=100,
        description="Database query timeout in milliseconds"
    )
    MAX_CONCURRENT_REQUESTS: int = Field(
        default=100,
        description="Maximum concurrent requests"
    )
    RATE_LIMIT_PER_MINUTE: int = Field(
        default=60,
        description="Rate limit per minute per client"
    )
    
    # Logging Configuration
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")
    LOG_FORMAT: str = Field(default="json", description="Log format (json or text)")
    LOG_FILE_PATH: Optional[str] = Field(
        default=None,
        description="Log file path (optional)"
    )
    LOG_ROTATION_SIZE: str = Field(
        default="100MB",
        description="Log file rotation size"
    )
    LOG_RETENTION_DAYS: int = Field(
        default=30,
        description="Log retention period in days"
    )
    
    # Monitoring Configuration
    ENABLE_METRICS: bool = Field(
        default=True,
        description="Enable Prometheus metrics"
    )
    METRICS_PORT: int = Field(default=9090, description="Metrics server port")
    HEALTH_CHECK_INTERVAL_SECONDS: int = Field(
        default=30,
        description="Health check interval in seconds"
    )
    SENTRY_DSN: Optional[str] = Field(
        default=None,
        description="Sentry DSN for error tracking"
    )
    
    # WebSocket Configuration
    WS_HEARTBEAT_INTERVAL: int = Field(
        default=30,
        description="WebSocket heartbeat interval in seconds"
    )
    WS_MAX_CONNECTIONS: int = Field(
        default=1000,
        description="Maximum WebSocket connections"
    )
    WS_MESSAGE_QUEUE_SIZE: int = Field(
        default=100,
        description="WebSocket message queue size"
    )
    
    # Email Configuration (for alerts)
    SMTP_SERVER: Optional[str] = Field(
        default=None,
        description="SMTP server for email alerts"
    )
    SMTP_PORT: int = Field(default=587, description="SMTP server port")
    SMTP_USERNAME: Optional[str] = Field(
        default=None,
        description="SMTP username"
    )
    SMTP_PASSWORD: Optional[str] = Field(
        default=None,
        description="SMTP password"
    )
    EMAIL_FROM: Optional[str] = Field(
        default=None,
        description="From email address"
    )
    
    # SMS Configuration (for critical alerts)
    TWILIO_ACCOUNT_SID: Optional[str] = Field(
        default=None,
        description="Twilio account SID"
    )
    TWILIO_AUTH_TOKEN: Optional[str] = Field(
        default=None,
        description="Twilio auth token"
    )
    TWILIO_PHONE_NUMBER: Optional[str] = Field(
        default=None,
        description="Twilio phone number"
    )
    
    # Webhook Configuration
    WEBHOOK_TIMEOUT_SECONDS: int = Field(
        default=10,
        description="Webhook request timeout in seconds"
    )
    WEBHOOK_RETRY_ATTEMPTS: int = Field(
        default=3,
        description="Number of webhook retry attempts"
    )
    WEBHOOK_RETRY_DELAY_SECONDS: int = Field(
        default=5,
        description="Delay between webhook retries in seconds"
    )
    
    # Data Retention
    DATA_RETENTION_YEARS: int = Field(
        default=2,
        description="Data retention period in years"
    )
    CLEANUP_INTERVAL_HOURS: int = Field(
        default=24,
        description="Data cleanup interval in hours"
    )
    ARCHIVE_OLD_DATA: bool = Field(
        default=True,
        description="Whether to archive old data before deletion"
    )
    
    # Development Settings
    DEBUG: bool = Field(default=False, description="Enable debug mode")
    RELOAD: bool = Field(default=False, description="Enable auto-reload")
    WORKERS: int = Field(default=4, description="Number of worker processes")
    
    # Production Settings
    TRUSTED_HOSTS: Optional[List[str]] = Field(
        default=None,
        description="List of trusted hosts"
    )
    SECURE_COOKIES: bool = Field(
        default=False,
        description="Use secure cookies"
    )
    HTTPS_ONLY: bool = Field(default=False, description="Enforce HTTPS only")
    
    # Cache Configuration
    REDIS_URL: Optional[str] = Field(
        default=None,
        description="Redis URL for caching"
    )
    CACHE_TTL_SECONDS: int = Field(
        default=300,
        description="Cache TTL in seconds"
    )
    ENABLE_CACHING: bool = Field(
        default=True,
        description="Enable caching"
    )
    
    # File Upload Configuration
    MAX_FILE_SIZE_MB: int = Field(
        default=10,
        description="Maximum file upload size in MB"
    )
    ALLOWED_FILE_TYPES: List[str] = Field(
        default=["image/jpeg", "image/png", "text/csv"],
        description="Allowed file types for upload"
    )
    UPLOAD_PATH: str = Field(
        default="/tmp/uploads",
        description="File upload path"
    )
    
    @validator("LOG_LEVEL")
    def validate_log_level(cls, v):
        """Validate log level is one of the allowed values."""
        allowed_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in allowed_levels:
            raise ValueError(f"LOG_LEVEL must be one of {allowed_levels}")
        return v.upper()
    
    @validator("LOG_FORMAT")
    def validate_log_format(cls, v):
        """Validate log format is either 'json' or 'text'."""
        if v.lower() not in ["json", "text"]:
            raise ValueError("LOG_FORMAT must be either 'json' or 'text'")
        return v.lower()
    
    @validator("MODEL_CONFIDENCE_THRESHOLD")
    def validate_confidence_threshold(cls, v):
        """Validate confidence threshold is between 0 and 1."""
        if not 0 <= v <= 1:
            raise ValueError("MODEL_CONFIDENCE_THRESHOLD must be between 0 and 1")
        return v
    
    @validator("RISK_SCORE_THRESHOLDS_LOW", "RISK_SCORE_THRESHOLDS_MEDIUM")
    def validate_risk_thresholds(cls, v):
        """Validate risk score thresholds are between 0 and 100."""
        if not 0 <= v <= 100:
            raise ValueError("Risk score thresholds must be between 0 and 100")
        return v
    
    @validator("CORS_ORIGINS", pre=True)
    def parse_cors_origins(cls, v):
        """Parse CORS origins from string or list."""
        if isinstance(v, str):
            # Handle JSON array string like '["http://localhost:3000", "http://localhost:8000"]'
            import json
            try:
                parsed = json.loads(v)
                if isinstance(parsed, list):
                    return parsed
            except (json.JSONDecodeError, ValueError):
                # Fall back to comma-separated parsing
                pass
            return [origin.strip() for origin in v.split(",")]
        return v
    
    @validator("TRUSTED_HOSTS", pre=True)
    def parse_trusted_hosts(cls, v):
        """Parse trusted hosts from string or list."""
        if v is None:
            return None
        if isinstance(v, str):
            return [host.strip() for host in v.split(",")]
        return v
    
    class Config:
        """Pydantic configuration."""
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached application settings.
    
    Uses lru_cache to ensure settings are loaded only once
    and cached for subsequent calls.
    
    Returns:
        Settings: Application settings instance
    """
    return Settings()