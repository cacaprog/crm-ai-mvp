from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    anthropic_api_key: str
    openclaw_webhook_secret: str
    google_client_id: str
    google_client_secret: str
    google_redirect_uri: str
    app_base_url: str

    model_config = {"env_file": ".env"}  # pydantic-settings v2 style


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
