"""Application configuration"""
from pydantic_settings import BaseSettings
from typing import Optional, List
from pydantic import field_validator


class Settings(BaseSettings):
    """Application settings from environment variables"""

    # App Settings
    APP_NAME: str = "Service Roster Display"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = False

    # Server Settings
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    LOG_LEVEL: str = "info"

    # Database
    DATABASE_PATH: str = "/data/roster.db"

    # Photo Cache
    PHOTO_CACHE_DIR: str = "/data/photos"
    PHOTO_CACHE_TTL_DAYS: int = 7
    THUMBNAIL_SIZE: tuple = (200, 200)
    MAX_FILE_SIZE_MB: int = 5

    # Planning Center
    PCO_CLIENT_ID: Optional[str] = None
    PCO_CLIENT_SECRET: Optional[str] = None
    PCO_SYNC_INTERVAL_MINUTES: int = 15
    PCO_PLANS_LOOKAHEAD_DAYS: int = 14

    # Google Drive
    GDRIVE_ENABLED: bool = True
    GDRIVE_CLIENT_ID: Optional[str] = None
    GDRIVE_CLIENT_SECRET: Optional[str] = None
    GDRIVE_FOLDER_ID: Optional[str] = None
    GDRIVE_SERVICE_ACCOUNT_FILE: Optional[str] = None  # Path to service account JSON

    # Security
    SECRET_KEY: str = "change-me-in-production"
    ALLOWED_ORIGINS: list = ["http://localhost:3000", "http://localhost:9059"]

    # Background Jobs
    SCHEDULE_SYNC_INTERVAL: int = 15  # minutes
    LIVE_CHECK_INTERVAL: int = 1  # minutes
    PHOTO_REFRESH_INTERVAL: int = 360  # minutes (6 hours)

    class Config:
        env_file = "../.env"  # Look in project root
        case_sensitive = True
        env_file_encoding = 'utf-8'


# Try to find .env in multiple locations
import os
from pathlib import Path

# Find project root (where .env actually is)
current_dir = Path(__file__).resolve().parent
project_root = current_dir.parent.parent.parent  # backend/app/core -> backend/app -> backend -> project root
env_path = project_root / ".env"

if env_path.exists():
    print(f"✅ Loading .env from: {env_path}")
    settings = Settings(_env_file=str(env_path))
    print(f"PCO_CLIENT_ID loaded: {'Yes' if settings.PCO_CLIENT_ID else 'No'}")
    print(f"PCO_CLIENT_SECRET loaded: {'Yes' if settings.PCO_CLIENT_SECRET else 'No'}")
else:
    print(f"⚠️  .env file not found at: {env_path}")
    settings = Settings()
