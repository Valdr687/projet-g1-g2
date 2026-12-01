from pydantic_settings import BaseSettings, SettingsConfigDict
from slowapi import Limiter
from slowapi.util import get_remote_address


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env file."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    SECRET_KEY: str
    JWT_ISSUER: str = "vauban-api"
    JWT_AUDIENCE: str = "vauban-frontend"
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_BYTES: int = 20 * 1024 * 1024
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    DATABASE_URL: str = "sqlite:///database.db"
    # Search: replay demo data until the real pipeline (Qdrant, BGE-M3, LLM) is connected
    DEMO_MODE: bool = True
    DEMO_STEP_DELAY: float = 0.8
    # Quotas: initial plan (searches per user and period length), then editable by admins
    QUOTA_LIMIT: int = 100
    QUOTA_RESET_DAYS: int = 30
    # Accounts: when True, a new account must be validated by an admin before it can log in
    ACCOUNT_VALIDATION: bool = False


settings = Settings()

# Rate limiter (shared across routers)
limiter = Limiter(key_func=get_remote_address)
