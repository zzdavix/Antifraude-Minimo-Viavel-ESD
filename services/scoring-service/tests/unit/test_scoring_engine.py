from datetime import datetime, timezone

from scoring_service.domain.scoring_engine import PlayerHistory, compute_risk_score

ALL_FLAGS_ENABLED = {
    "risk.threshold.quarantine": {"value": 75},
    "risk.factors.device_fingerprint.enabled": {"enabled": True, "weight": 0.3},
    "risk.factors.velocity.enabled": {"enabled": True, "weight": 0.3},
    "risk.factors.choice_pattern.enabled": {"enabled": True, "weight": 0.2},
    "risk.factors.account_correlation.enabled": {"enabled": True, "weight": 0.2},
}


def test_clean_history_scores_low_and_does_not_trigger_quarantine():
    result = compute_risk_score(
        player_id="player_1",
        device_fingerprint_value="fp_1",
        occurred_at=datetime.now(timezone.utc),
        amount=50.0,
        history=PlayerHistory(),
        flags=ALL_FLAGS_ENABLED,
    )
    assert result.risk_level == "LOW"
    assert result.quarantine_triggered is False


def test_bot_like_pattern_triggers_quarantine():
    now = datetime.now(timezone.utc)
    history = PlayerHistory(
        fingerprints=["fp_2", "fp_3"],
        timestamps=[now for _ in range(20)],
        amounts=[10.0, 10.0, 10.0, 10.0],
        related_player_ids=["player_2", "player_3", "player_4"],
    )
    result = compute_risk_score(
        player_id="player_1",
        device_fingerprint_value="fp_1",
        occurred_at=now,
        amount=10.0,
        history=history,
        flags=ALL_FLAGS_ENABLED,
    )
    assert result.score >= 75.0
    assert result.quarantine_triggered is True
    assert result.risk_level in {"HIGH", "CRITICAL"}


def test_disabled_factor_is_excluded_and_weights_renormalize():
    flags = dict(ALL_FLAGS_ENABLED)
    flags["risk.factors.account_correlation.enabled"] = {"enabled": False, "weight": 0.2}

    result = compute_risk_score(
        player_id="player_1",
        device_fingerprint_value="fp_1",
        occurred_at=datetime.now(timezone.utc),
        amount=50.0,
        history=PlayerHistory(related_player_ids=["player_2", "player_9"]),
        flags=flags,
    )
    assert result.factors["account_correlation"] == 60.0  # fator ainda é calculado...
    assert result.score == 0.0  # ...mas não entra no score porque está desligado


def test_custom_threshold_from_flags_is_respected():
    flags = dict(ALL_FLAGS_ENABLED)
    flags["risk.threshold.quarantine"] = {"value": 10}

    result = compute_risk_score(
        player_id="player_1",
        device_fingerprint_value="fp_1",
        occurred_at=datetime.now(timezone.utc),
        amount=50.0,
        history=PlayerHistory(related_player_ids=["player_2", "player_9"]),
        flags=flags,
    )
    assert result.threshold == 10.0
    assert result.score >= 10.0
    assert result.quarantine_triggered is True
