from pydantic_settings import BaseSettings, SettingsConfigDict
from slowapi import Limiter
from slowapi.util import get_remote_address


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env file."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    DATABASE_URL: str = "sqlite:///database.db"
    # Search: replay demo data until the real pipeline (Qdrant, BGE-M3, LLM) is connected
    DEMO_MODE: bool = True
    DEMO_STEP_DELAY: float = 0.8
    # Quotas: number of searches per user and per period
    QUOTA_LIMIT: int = 100
    QUOTA_RESET_DAYS: int = 30


settings = Settings()

# Rate limiter (shared across routers)
limiter = Limiter(key_func=get_remote_address)
