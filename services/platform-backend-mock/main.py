"""Simula o "Backend da Plataforma" — sistema de jogos legado, externo ao
Motor de Antifraude. Contrato deliberadamente diferente do modelo interno
(subject_id/restriction_type/motive_code em vez de player_id/score/reason)
para que o Anti-corruption Layer do quarantine-service tenha uma tradução
real a fazer, não um passthrough.

/admin/chaos permite forçar falhas determinísticas para testar o Circuit
Breaker e o caminho de compensação da SAGA sem depender de matar o container.
"""

import asyncio
import itertools
from datetime import datetime, timezone
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="Platform Backend (mock)")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_restrictions: dict[str, str] = {}
_chaos_mode: Literal["normal", "fail_all", "timeout", "intermittent"] = "normal"
_intermittent_counter = itertools.count(1)


class RestrictionRequest(BaseModel):
    restriction_type: str
    motive_code: str
    origin_system: str
    correlation_ref: str
    requested_at_utc: str


class ChaosRequest(BaseModel):
    mode: Literal["normal", "fail_all", "timeout", "intermittent"]


async def _apply_chaos() -> None:
    if _chaos_mode == "fail_all":
        raise HTTPException(status_code=503, detail="platform-backend-mock: chaos mode fail_all")
    if _chaos_mode == "timeout":
        await asyncio.sleep(5)
    if _chaos_mode == "intermittent" and next(_intermittent_counter) % 3 == 0:
        raise HTTPException(status_code=503, detail="platform-backend-mock: chaos mode intermittent")


@app.post("/v1/subjects/{subject_id}/restrictions")
async def apply_restriction(subject_id: str, body: RestrictionRequest) -> dict:
    await _apply_chaos()
    _restrictions[subject_id] = "ACTIVE"
    return {
        "subject_id": subject_id,
        "restriction_status": "ACTIVE",
        "external_ref": f"ext-{subject_id}-{body.correlation_ref[:8]}",
        "applied_at_utc": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/v1/subjects/{subject_id}/restrictions/lift")
async def lift_restriction(subject_id: str) -> dict:
    await _apply_chaos()
    _restrictions[subject_id] = "NONE"
    return {
        "subject_id": subject_id,
        "restriction_status": "NONE",
        "lifted_at_utc": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/admin/chaos")
def set_chaos(body: ChaosRequest) -> dict:
    global _chaos_mode
    _chaos_mode = body.mode
    return {"mode": _chaos_mode}


@app.get("/admin/state")
def get_state() -> dict:
    return {"chaos_mode": _chaos_mode, "restrictions": _restrictions}


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "platform-backend-mock"}
