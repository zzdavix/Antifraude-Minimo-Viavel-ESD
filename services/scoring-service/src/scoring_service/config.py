from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    database_url: str = "postgresql+psycopg://antifraude:antifraude@localhost:5432/antifraude_db"
    redis_url: str = "redis://localhost:6379/0"
    api_key: str = "dev-local-key"
    outbox_poll_interval_seconds: float = 0.5
    feature_flag_cache_ttl_seconds: float = 5.0
    history_window_size: int = 50
    related_account_window_seconds: int = 300


settings = Settings()
