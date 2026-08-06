import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from quarantine_service.models.db_models import QuarantineCaseModel

TERMINAL_STATUSES = {"BLOCKED", "COMPENSATED", "RELEASED", "MANUALLY_BLOCKED"}
RELEASABLE_STATUSES = {"BLOCKED", "COMPENSATED", "MANUALLY_BLOCKED"}
MANUAL_BLOCKABLE_STATUSES = {"COMPENSATED"}


class CaseNotReleasableError(Exception):
    def __init__(self, status: str) -> None:
        self.status = status
        super().__init__(f"case cannot be released from status {status}")


class CaseNotManualBlockableError(Exception):
    def __init__(self, status: str) -> None:
        self.status = status
        super().__init__(f"case cannot be manually blocked from status {status}")


def upsert_case(
    session: Session,
    *,
    case_id: uuid.UUID,
    player_id: str,
    status: str,
    score_at_trigger: float,
    reason: str,
    saga_state: list[dict],
) -> QuarantineCaseModel:
    case = session.get(QuarantineCaseModel, case_id)
    if case is None:
        case = QuarantineCaseModel(case_id=case_id, player_id=player_id)
        session.add(case)
    case.status = status
    case.score_at_trigger = score_at_trigger
    case.reason = reason
    case.saga_state = saga_state
    if status in TERMINAL_STATUSES and case.closed_at is None:
        case.closed_at = datetime.now(timezone.utc)
    session.flush()
    return case


def get_queue(session: Session, status: str | None, limit: int) -> list[QuarantineCaseModel]:
    stmt = select(QuarantineCaseModel).order_by(QuarantineCaseModel.opened_at.desc()).limit(limit)
    if status:
        stmt = stmt.where(QuarantineCaseModel.status == status)
    return list(session.scalars(stmt))


def get_case(session: Session, case_id: uuid.UUID) -> QuarantineCaseModel | None:
    return session.get(QuarantineCaseModel, case_id)


def get_queue_for_player(session: Session, player_id: str) -> list[QuarantineCaseModel]:
    stmt = (
        select(QuarantineCaseModel)
        .where(QuarantineCaseModel.player_id == player_id)
        .order_by(QuarantineCaseModel.opened_at.desc())
    )
    return list(session.scalars(stmt))


def manual_block_case(session: Session, case_id: uuid.UUID, *, analyst: str, notes: str) -> QuarantineCaseModel | None:
    """Analista confirma que bloqueou o jogador por um canal fora do sistema
    (ex.: ligou pro time de operações), depois que o bloqueio automático via
    ACL/Circuit Breaker falhou (status COMPENSATED — ver ADR-002, caminho de
    compensação). Não chama o Backend da Plataforma de novo."""
    case = session.get(QuarantineCaseModel, case_id)
    if case is None:
        return None
    if case.status not in MANUAL_BLOCKABLE_STATUSES:
        raise CaseNotManualBlockableError(case.status)
    now = datetime.now(timezone.utc)
    case.status = "MANUALLY_BLOCKED"
    case.closed_at = now
    case.saga_state = [
        *case.saga_state,
        {
            "step": "MANUAL_BLOCK_CONFIRMED",
            "status": "OK",
            "at": now.isoformat(),
            "detail": f"confirmado por {analyst}: {notes}",
        },
    ]
    session.flush()
    return case


def release_case(session: Session, case_id: uuid.UUID, *, analyst: str, reason: str) -> QuarantineCaseModel | None:
    case = session.get(QuarantineCaseModel, case_id)
    if case is None:
        return None
    if case.status not in RELEASABLE_STATUSES:
        raise CaseNotReleasableError(case.status)
    now = datetime.now(timezone.utc)
    case.status = "RELEASED"
    case.released_by = analyst
    case.released_reason = reason
    case.closed_at = now
    case.saga_state = [
        *case.saga_state,
        {"step": "MANUAL_RELEASE", "status": "OK", "at": now.isoformat(), "detail": f"liberado por {analyst}: {reason}"},
    ]
    session.flush()
    return case
