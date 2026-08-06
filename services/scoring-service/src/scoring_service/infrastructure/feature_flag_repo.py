import time

from sqlalchemy import select
from sqlalchemy.orm import Session

from scoring_service.models.db_models import FeatureFlagModel

_cache: dict[str, dict] = {}
_cache_loaded_at: float = 0.0


def get_flags(session: Session, ttl_seconds: float) -> dict[str, dict]:
    """Feature Flag pattern: lê da tabela feature_flags.flags com cache TTL em memória
    para não bater no Postgres a cada evento (ver ADR-004 para o trade-off vs. Unleash)."""
    global _cache, _cache_loaded_at
    now = time.monotonic()
    if _cache and (now - _cache_loaded_at) < ttl_seconds:
        return _cache

    rows = session.scalars(select(FeatureFlagModel)).all()
    _cache = {row.key: row.value for row in rows}
    _cache_loaded_at = now
    return _cache


def invalidate_cache() -> None:
    global _cache_loaded_at
    _cache_loaded_at = 0.0
