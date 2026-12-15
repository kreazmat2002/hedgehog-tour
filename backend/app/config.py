from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    db_dsn: str = "postgresql://postgres:postgres@localhost:5432/eg_tour"
    jwt_secret: str = "ezhtur-coursework-secret-key"
    jwt_algorithm: str = "HS256"

    class Config:
        env_file = ".env"


settings = Settings()
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    db_dsn: str = "postgresql://postgres:postgres@localhost:5432/hedgehog-tour"

    llm_api_key: str = ""
    llm_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai/"
    llm_model: str = "gemini-2.5-flash"

    ticket_provider_mode: str = "mock"  # "mock" | "live"
    ticket_api_key: str = ""
    ticket_api_base_url: str = ""

    app_host: str = "0.0.0.0"
    app_port: int = 8000
    cors_origins: list[str] = ["http://localhost:5173"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
