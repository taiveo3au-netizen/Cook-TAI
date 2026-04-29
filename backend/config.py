"""
Cấu hình ứng dụng - đọc từ biến môi trường (.env).
"""
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # AI provider
    AI_PROVIDER: str = "minimax"

    # Minimax
    MINIMAX_API_KEY: Optional[str] = None
    MINIMAX_BASE_URL: str = "https://api.minimax.io/v1"
    MINIMAX_MODEL: str = "MiniMax-Text-01"

    # OpenAI
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4o-mini"

    # Gemini
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-1.5-flash"

    # Ollama
    OLLAMA_BASE_URL: str = "http://localhost:11434/v1"
    OLLAMA_MODEL: str = "llama3.1"

    # LM Studio
    LMSTUDIO_BASE_URL: str = "http://localhost:1234/v1"
    LMSTUDIO_MODEL: str = "local-model"

    # Custom
    CUSTOM_API_KEY: Optional[str] = None
    CUSTOM_BASE_URL: Optional[str] = None
    CUSTOM_MODEL: Optional[str] = None

    # Instagram
    FACEBOOK_APP_ACCESS_TOKEN: Optional[str] = None

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # DB - SQLite (local) hoặc Postgres (cloud)
    # Vd: postgresql://user:pass@host:5432/db
    DATABASE_URL: str = "sqlite:///./recipes.db"

    # Basic Auth (optional) - chỉ kích hoạt khi cả 2 đều có giá trị.
    # Khi deploy cloud: BẮT BUỘC nên đặt để app không công khai cho cả thế giới.
    # Khi chạy local: để trống cả 2.
    AUTH_USERNAME: Optional[str] = None
    AUTH_PASSWORD: Optional[str] = None


settings = Settings()


def auth_enabled() -> bool:
    return bool(settings.AUTH_USERNAME and settings.AUTH_PASSWORD)
