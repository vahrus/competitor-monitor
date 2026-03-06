from __future__ import annotations

from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    openai_api_key: str | None = None
    openai_text_model: str = "gpt-4.1"
    openai_vision_model: str = "gpt-4o-mini"

    history_path: str = "history.json"

    selenium_headless: bool = True
    selenium_pageload_timeout_seconds: int = 25


settings = Settings()


class HealthResponse(BaseModel):
    ok: bool
    text_model: str
    vision_model: str
