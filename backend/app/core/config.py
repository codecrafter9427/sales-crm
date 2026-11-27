"""Application settings from environment placeholders."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Prefer backend/.env, then product-root ../.env (from Setup docs)
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Sales CRM"
    app_env: str = "development"
    debug: bool = True

    api_host: str = "0.0.0.0"
    api_port: int = 8002
    api_prefix: str = "/api/v1"
    cors_origins: str = "http://localhost:3002"

    database_url: str = (
        "postgresql+psycopg://salescrm:salescrm_dev_password@localhost:5433/salescrm"
    )

    demo_user_email: str = "demo@salescrm.local"
    demo_user_password: str = "demo"
    allow_demo_login: bool = True
    password_min_length: int = 8
    secret_key: str = "change-me-local-dev-only-use-32plus-chars"
    access_token_expire_minutes: int = 60

    # Login rate limit (in-memory; per-process)
    login_rate_limit: int = 20
    login_rate_window_seconds: int = 60

    # Insights connector — env token fallback (hashed keys preferred in DB)
    insights_connector_token: str | None = None
    insights_connector_org_id: str | None = None
    connector_rate_limit: int = 60
    connector_rate_window_seconds: int = 60

    ai_provider: str = "demo"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env.strip().lower() == "production"

    def assert_production_safe(self) -> None:
        """Fail fast when production misconfiguration would ship insecure defaults."""
        if not self.is_production:
            return
        if self.secret_key.startswith("change-me") or len(self.secret_key) < 32:
            raise RuntimeError(
                "APP_ENV=production requires a strong SECRET_KEY "
                "(≥32 chars, not the local placeholder)."
            )
        if self.debug:
            raise RuntimeError("APP_ENV=production requires DEBUG=false")
        if self.allow_demo_login:
            raise RuntimeError(
                "APP_ENV=production requires ALLOW_DEMO_LOGIN=false "
                "(demo JWT login must be disabled)."
            )


@lru_cache
def get_settings() -> Settings:
    return Settings()
