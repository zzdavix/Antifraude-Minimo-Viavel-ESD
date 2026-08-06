from fastapi import APIRouter

from scoring_service.config import settings
from scoring_service.infrastructure import feature_flag_repo
from scoring_service.infrastructure.db import session_scope

router = APIRouter()


@router.get("/api/v1/flags")
def list_flags() -> dict:
    with session_scope() as session:
        return feature_flag_repo.get_flags(session, settings.feature_flag_cache_ttl_seconds)
