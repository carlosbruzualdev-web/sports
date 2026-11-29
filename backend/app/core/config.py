"""
Application configuration using Pydantic Settings.
"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings."""

    # API
    API_TITLE: str = "Sports Betting Platform API"
    API_VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # Security
    SECRET_KEY: str = "your_secret_key_here"
    ALLOWED_ORIGINS: list = ["http://localhost:3000", "http://localhost:8000"]

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://sbp_user:sbp_password@localhost:5432/sports_betting_platform"
    DATABASE_ECHO: bool = False
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10

    # External APIs
    KALSHI_API_KEY: str = ""
    POLYMARKET_API_KEY: Optional[str] = ""

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_SQL_QUERIES: bool = False

    # Risk Management
    KELLY_FRACTION: float = 0.25
    MAX_EXPOSURE_PCT: float = 5.0
    MIN_CONFIDENCE: float = 0.55
    MAX_ODDS: float = 10.0
    MIN_ODDS: float = 1.01

    # Probability Calibration
    DEVIG_METHOD: str = "multiplicative"  # 'multiplicative' or 'shin'

    # Backtesting
    INITIAL_BANKROLL: float = 10000.0
    MIN_ROI_THRESHOLD: float = -0.05

    # Pagination
    DEFAULT_PAGE_SIZE: int = 50
    MAX_PAGE_SIZE: int = 500

    # Feature Flags
    ENABLE_LIVE_ODDS: bool = True
    ENABLE_BACKTEST_ENGINE: bool = True
    ENABLE_MULTI_SPORT_MAPPINGS: bool = True
    TRACK_PREDICTIONS: bool = True
    TRACK_BACKTEST_RUNS: bool = True

    # Task Queue (for future workers)
    TASK_QUEUE_BROKER: str = "redis://localhost:6379/0"
    WORKER_CONCURRENCY: int = 4
    ODDS_FETCH_INTERVAL_MINUTES: int = 5

    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()
