from pydantic import BaseModel


class RestrictionRequest(BaseModel):
    """Contrato EXTERNO do Backend da Plataforma — nomes deliberadamente
    diferentes do modelo interno (motive_code em vez de reason, correlation_ref
    em vez de correlation_id) para que a tradução do ACL seja real."""

    restriction_type: str
    motive_code: str
    origin_system: str
    correlation_ref: str
    requested_at_utc: str


class RestrictionResult(BaseModel):
    success: bool
    external_ref: str | None = None
    error: str | None = None
