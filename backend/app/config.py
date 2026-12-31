from functools import lru_cache

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    env: str = "development"
    database_url: str = "postgresql+psycopg://qs:qs_dev_pw@localhost:5432/qanoon"
    jwt_secret: str = Field(default="", min_length=0)
    jwt_issuer: str = "qanoon-saathi"
    jwt_audience: str = "qanoon-saathi-web"
    access_token_minutes: int = 15
    refresh_token_days: int = 14
    frontend_origin: str = "http://localhost:5173"
    cookie_secure: bool = False
    upload_dir: str = "uploads"
    max_upload_mb: int = 10
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    ai_enabled: bool = False
    anthropic_api_key: str = ""
    ai_model: str = "claude-haiku-5-5"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-1.5-flash"
    ai_provider: str = "gemini"   # "gemini" | "anthropic" | "none"
    ai_timeout_seconds: int = 30
    mail_from: str = "Qanoon Saathi <no-reply@qanoonsaathi.pk>"

    @model_validator(mode="after")
    def _require_secret_in_production(self):
        if self.env == "production":
            if len(self.jwt_secret) < 32:
                raise ValueError("JWT_SECRET must be at least 32 characters in production")
            if not self.cookie_secure:
                raise ValueError("COOKIE_SECURE must be true in production")
        elif not self.jwt_secret:
            # Dev-only fallback so the app boots; never used when ENV=production.
            self.jwt_secret = "dev-only-secret-change-me-0123456789abcdef"
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
