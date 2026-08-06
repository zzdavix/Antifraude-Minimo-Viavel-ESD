from quarantine_service.acl.contracts import RestrictionResult
from quarantine_service.saga import steps

SCORE_EVENT = {"player_id": "player_1", "score": 82.5, "threshold": 75}


def test_successful_block_moves_case_to_blocked():
    outcome = steps.decide_block_outcome(RestrictionResult(success=True, external_ref="ext-1"), SCORE_EVENT)
    assert outcome["status"] == "BLOCKED"
    assert outcome["alert_type"] == "QUARANTINE_ALERT"
    assert outcome["step"]["step"] == "BLOCK_PLATFORM"
    assert outcome["step"]["status"] == "OK"


def test_failed_block_triggers_compensation_and_manual_review():
    outcome = steps.decide_block_outcome(
        RestrictionResult(success=False, error="circuit_open: breaker is open"), SCORE_EVENT
    )
    assert outcome["status"] == "COMPENSATED"
    assert outcome["alert_type"] == "MANUAL_REVIEW_REQUIRED"
    assert outcome["step"]["status"] == "FAILED"
    assert "circuit_open" in outcome["step"]["detail"]
