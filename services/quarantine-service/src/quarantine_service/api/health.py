from fastapi import APIRouter

from quarantine_service.resilience.circuit_breaker import breaker

router = APIRouter()


@router.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "service": "quarantine-service",
        "circuit_breaker": {"state": breaker.current_state, "fail_counter": breaker.fail_counter},
    }
