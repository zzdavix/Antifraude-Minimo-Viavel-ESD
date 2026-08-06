from datetime import datetime, timedelta, timezone

from scoring_service.domain.factors import (
    account_correlation,
    choice_pattern,
    device_fingerprint,
    velocity,
)


def test_device_fingerprint_no_reuse_scores_zero():
    assert device_fingerprint.score("fp_1", ["fp_1", "fp_1"]) == 0.0


def test_device_fingerprint_multiple_devices_scores_high():
    result = device_fingerprint.score("fp_3", ["fp_1", "fp_2"])
    assert result == 50.0


def test_velocity_under_burst_threshold_scores_zero():
    now = datetime.now(timezone.utc)
    recent = [now - timedelta(seconds=i * 20) for i in range(1, 4)]
    assert velocity.score(now, recent) == 0.0


def test_velocity_burst_scores_high():
    now = datetime.now(timezone.utc)
    recent = [now - timedelta(seconds=i) for i in range(1, 20)]
    result = velocity.score(now, recent)
    assert result > 0.0


def test_choice_pattern_needs_minimum_samples():
    assert choice_pattern.score(10.0, [10.0, 10.0]) == 0.0


def test_choice_pattern_identical_amounts_scores_high():
    result = choice_pattern.score(10.0, [10.0, 10.0, 10.0, 10.0])
    assert result == 100.0


def test_choice_pattern_varied_amounts_scores_zero():
    result = choice_pattern.score(50.0, [5.0, 80.0, 12.0, 33.0])
    assert result == 0.0


def test_account_correlation_no_related_players_scores_zero():
    assert account_correlation.score([], "player_1") == 0.0


def test_account_correlation_related_players_scores_high():
    result = account_correlation.score(["player_2", "player_3"], "player_1")
    assert result == 60.0
