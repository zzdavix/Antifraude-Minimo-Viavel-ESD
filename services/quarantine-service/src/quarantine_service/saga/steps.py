from datetime import datetime, timezone

from quarantine_service.acl.contracts import RestrictionResult


def saga_step(step: str, status: str, detail: str) -> dict:
    return {"step": step, "status": status, "at": datetime.now(timezone.utc).isoformat(), "detail": detail}


def decide_block_outcome(result: RestrictionResult, score_event: dict) -> dict:
    """Passo de decisão da SAGA, isolado de I/O para ser testável em
    isolamento (ver ADR-002): dado o resultado da tentativa de bloqueio no
    Backend da Plataforma (via ACL + Circuit Breaker), decide o desfecho —
    sucesso segue para BLOCKED, falha aciona compensação + revisão manual."""
    if result.success:
        return {
            "status": "BLOCKED",
            "alert_type": "QUARANTINE_ALERT",
            "message": (
                f"Jogador {score_event['player_id']} bloqueado: "
                f"score {score_event['score']} (threshold {score_event['threshold']})"
            ),
            "step": saga_step("BLOCK_PLATFORM", "OK", f"external_ref={result.external_ref}"),
        }
    return {
        "status": "COMPENSATED",
        "alert_type": "MANUAL_REVIEW_REQUIRED",
        "message": (
            f"Falha ao bloquear {score_event['player_id']} no Backend da Plataforma "
            f"({result.error}); marcação interna revertida, intervenção manual necessária"
        ),
        "step": saga_step("BLOCK_PLATFORM", "FAILED", result.error or "unknown error"),
    }
