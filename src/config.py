from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str
    anthropic_api_key: str
    openclaw_webhook_secret: str
    google_client_id: str
    google_client_secret: str
    google_redirect_uri: str
    app_base_url: str

    class Config:
        env_file = ".env"

settings = Settings()
