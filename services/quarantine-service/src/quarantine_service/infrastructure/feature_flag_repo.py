import time

from sqlalchemy import select
from sqlalchemy.orm import Session

from quarantine_service.models.db_models import FeatureFlagModel

_cache: dict[str, dict] = {}
_cache_loaded_at: float = 0.0


def get_flags(session: Session, ttl_seconds: float) -> dict[str, dict]:
    global _cache, _cache_loaded_at
    now = time.monotonic()
    if _cache and (now - _cache_loaded_at) < ttl_seconds:
        return _cache
    rows = session.scalars(select(FeatureFlagModel)).all()
    _cache = {row.key: row.value for row in rows}
    _cache_loaded_at = now
    return _cache


def upsert_flag(session: Session, key: str, value: dict, updated_by: str) -> FeatureFlagModel:
    flag = session.get(FeatureFlagModel, key)
    if flag is None:
        flag = FeatureFlagModel(key=key)
        session.add(flag)
    flag.value = value
    flag.updated_by = updated_by
    session.flush()
    invalidate_cache()
    return flag


def invalidate_cache() -> None:
    global _cache_loaded_at
    _cache_loaded_at = 0.0
