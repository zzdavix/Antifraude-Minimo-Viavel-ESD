import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from quarantine_service.acl import platform_backend_client
from quarantine_service.infrastructure import event_store_repo, feature_flag_repo, read_model_repo
from quarantine_service.infrastructure.db import session_scope

router = APIRouter()


class ReleaseRequest(BaseModel):
    analyst: str
    reason: str


class ManualBlockRequest(BaseModel):
    analyst: str
    notes: str


class FlagUpdateRequest(BaseModel):
    value: dict
    updated_by: str


@router.post("/api/v1/quarantine/{case_id}/release")
def release_case(case_id: uuid.UUID, body: ReleaseRequest) -> dict:
    with session_scope() as session:
        case = read_model_repo.get_case(session, case_id)
        if case is None:
            raise HTTPException(status_code=404, detail="case not found")
        if case.status not in read_model_repo.RELEASABLE_STATUSES:
            raise HTTPException(status_code=409, detail=f"case is in status {case.status}, cannot be released")
        previous_status = case.status
        player_id = case.player_id

    # Só existe restrição de fato no Backend da Plataforma se o bloqueio
    # externo teve sucesso (status BLOCKED). Em COMPENSATED, o bloqueio
    # externo nunca foi aplicado (foi revertido internamente pela SAGA).
    lift_result = platform_backend_client.lift_player(player_id=player_id) if previous_status == "BLOCKED" else None

    with session_scope() as session:
        try:
            case = read_model_repo.release_case(session, case_id, analyst=body.analyst, reason=body.reason)
        except read_model_repo.CaseNotReleasableError as exc:
            raise HTTPException(status_code=409, detail=f"case is in status {exc.status}, cannot be released") from exc
        if case is None:
            raise HTTPException(status_code=404, detail="case not found")

        event_store_repo.append_event(
            session,
            aggregate_type="quarantine_case",
            aggregate_id=str(case_id),
            player_id=case.player_id,
            event_type="QUARANTINE_RELEASED",
            payload={
                "case_id": str(case_id),
                "analyst": body.analyst,
                "reason": body.reason,
                "platform_lift": lift_result.model_dump() if lift_result else None,
            },
            metadata={"source_service": "quarantine-service"},
        )

        return {"case_id": str(case.case_id), "status": case.status, "released_at": case.closed_at.isoformat()}


@router.post("/api/v1/quarantine/{case_id}/manual-block")
def confirm_manual_block(case_id: uuid.UUID, body: ManualBlockRequest) -> dict:
    with session_scope() as session:
        try:
            case = read_model_repo.manual_block_case(session, case_id, analyst=body.analyst, notes=body.notes)
        except read_model_repo.CaseNotManualBlockableError as exc:
            raise HTTPException(
                status_code=409, detail=f"case is in status {exc.status}, cannot be manually blocked"
            ) from exc
        if case is None:
            raise HTTPException(status_code=404, detail="case not found")

        event_store_repo.append_event(
            session,
            aggregate_type="quarantine_case",
            aggregate_id=str(case_id),
            player_id=case.player_id,
            event_type="PLAYER_MANUALLY_BLOCKED",
            payload={"case_id": str(case_id), "analyst": body.analyst, "notes": body.notes},
            metadata={"source_service": "quarantine-service"},
        )

        return {"case_id": str(case.case_id), "status": case.status, "resolved_at": case.closed_at.isoformat()}


@router.put("/api/v1/flags/{key}")
def update_flag(key: str, body: FlagUpdateRequest) -> dict:
    with session_scope() as session:
        flag = feature_flag_repo.upsert_flag(session, key, body.value, body.updated_by)
        return {"key": flag.key, "value": flag.value, "updated_by": flag.updated_by}
