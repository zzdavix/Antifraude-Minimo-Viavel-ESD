from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    database_url: str = "postgresql+psycopg://antifraude:antifraude@localhost:5432/antifraude_db"
    redis_url: str = "redis://localhost:6379/0"
    platform_backend_url: str = "http://localhost:8003"
    notification_service_url: str = "http://localhost:3000"
    outbox_poll_interval_seconds: float = 0.5
    feature_flag_cache_ttl_seconds: float = 5.0
    circuit_breaker_fail_max: int = 3
    circuit_breaker_reset_timeout: int = 15


settings = Settings()
