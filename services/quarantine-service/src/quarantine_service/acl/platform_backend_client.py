from datetime import datetime, timezone

import httpx
import pybreaker

from quarantine_service.acl.contracts import RestrictionRequest, RestrictionResult
from quarantine_service.config import settings
from quarantine_service.resilience.circuit_breaker import breaker

_REASON_TO_MOTIVE_CODE = {
    "RISK_THRESHOLD_EXCEEDED": "FRAUD_RISK_THRESHOLD",
}


def translate_block_request(reason: str, correlation_id: str) -> RestrictionRequest:
    """Anti-corruption Layer: traduz o modelo interno do antifraude (reason,
    correlation_id) para o contrato externo do Backend da Plataforma, isolando
    o domínio antifraude de mudanças no sistema legado."""
    return RestrictionRequest(
        restriction_type="FULL_BLOCK",
        motive_code=_REASON_TO_MOTIVE_CODE.get(reason, "FRAUD_RISK_THRESHOLD"),
        origin_system="antifraude-engine",
        correlation_ref=correlation_id,
        requested_at_utc=datetime.now(timezone.utc).isoformat(),
    )


@breaker
def _call_block(subject_id: str, request: RestrictionRequest) -> httpx.Response:
    with httpx.Client(base_url=settings.platform_backend_url, timeout=3.0) as client:
        response = client.post(f"/v1/subjects/{subject_id}/restrictions", json=request.model_dump())
        response.raise_for_status()
        return response


@breaker
def _call_lift(subject_id: str) -> httpx.Response:
    with httpx.Client(base_url=settings.platform_backend_url, timeout=3.0) as client:
        response = client.post(f"/v1/subjects/{subject_id}/restrictions/lift")
        response.raise_for_status()
        return response


def block_player(*, player_id: str, reason: str, correlation_id: str) -> RestrictionResult:
    request = translate_block_request(reason, correlation_id)
    try:
        response = _call_block(player_id, request)
        return RestrictionResult(success=True, external_ref=response.json().get("external_ref"))
    except pybreaker.CircuitBreakerError as exc:
        return RestrictionResult(success=False, error=f"circuit_open: {exc}")
    except httpx.HTTPError as exc:
        return RestrictionResult(success=False, error=str(exc))


def lift_player(*, player_id: str) -> RestrictionResult:
    try:
        response = _call_lift(player_id)
        return RestrictionResult(success=True, external_ref=response.json().get("subject_id"))
    except pybreaker.CircuitBreakerError as exc:
        return RestrictionResult(success=False, error=f"circuit_open: {exc}")
    except httpx.HTTPError as exc:
        return RestrictionResult(success=False, error=str(exc))
