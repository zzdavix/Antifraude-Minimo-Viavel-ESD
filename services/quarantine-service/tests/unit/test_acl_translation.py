import os

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://antifraude:antifraude@localhost:5432/antifraude_db")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")

from quarantine_service.acl.platform_backend_client import translate_block_request  # noqa: E402


def test_translate_maps_internal_reason_to_external_motive_code():
    request = translate_block_request("RISK_THRESHOLD_EXCEEDED", "corr-123")
    assert request.motive_code == "FRAUD_RISK_THRESHOLD"
    assert request.restriction_type == "FULL_BLOCK"
    assert request.correlation_ref == "corr-123"
    assert request.origin_system == "antifraude-engine"


def test_translate_falls_back_to_default_motive_code_for_unknown_reason():
    request = translate_block_request("SOMETHING_ELSE", "corr-456")
    assert request.motive_code == "FRAUD_RISK_THRESHOLD"
