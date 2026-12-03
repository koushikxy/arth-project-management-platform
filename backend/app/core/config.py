from functools import lru_cache

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_SECRET = "dev-only-secret-key-change-me-before-deploying"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"
    database_url: str = "postgresql+psycopg://taskboard:taskboard@localhost:5432/taskboard"
    secret_key: str = DEV_SECRET
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    cors_allowed_origins: str = "http://localhost:5173"
    cookie_secure: bool = False
    log_level: str = "INFO"
    docs_enabled: bool = True
    rate_limit_enabled: bool = True
    seed_demo: bool = False
    redis_url: str = ""
    app_url: str = "http://localhost:3000"
    smtp_host: str = ""
    smtp_port: int = 1025
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_tls: bool = False
    mail_from: str = "Taskboard <noreply@taskboard.local>"
    upload_dir: str = "uploads"
    max_upload_mb: int = 5

    @field_validator("jwt_algorithm")
    @classmethod
    def check_algorithm(cls, value: str) -> str:
        if value not in {"HS256", "HS384", "HS512"}:
            raise ValueError("JWT_ALGORITHM must be HS256, HS384 or HS512")
        return value

    @model_validator(mode="after")
    def check_production(self):
        if self.environment.strip().lower() != "production":
            return self
        weak = self.secret_key == DEV_SECRET or "change-me" in self.secret_key
        if weak or len(self.secret_key) < 32:
            raise ValueError("SECRET_KEY must be a random string of 32+ characters in production")
        if not self.cookie_secure:
            raise ValueError("COOKIE_SECURE must be true in production (serve the app over HTTPS)")
        return self

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.cors_allowed_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
