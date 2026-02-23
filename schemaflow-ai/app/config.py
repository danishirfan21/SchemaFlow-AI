from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "SchemaFlow AI"
    environment: str = "development"
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    openai_model: str = "gpt-4o-mini"
    database_url: str = "postgresql+psycopg://schemaflow:schemaflow@db:5432/schemaflow"
    log_level: str = "INFO"
    request_timeout_seconds: int = 45
    max_input_chars: int = 20000
    max_requests_per_minute: int = 60
    llm_retry_attempts: int = 2
    enable_db_init: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        populate_by_name=True,
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()