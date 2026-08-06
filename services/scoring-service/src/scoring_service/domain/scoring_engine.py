from dataclasses import dataclass, field
from datetime import datetime

from scoring_service.domain.factors import (
    account_correlation,
    choice_pattern,
    device_fingerprint,
    velocity,
)

# Nome do fator -> chave da feature flag que liga/desliga e pesa esse fator.
# Padrão Feature Flag: qualquer fator pode ser desabilitado sem novo deploy,
# e o peso dos fatores restantes é renormalizado automaticamente.
FACTOR_FLAG_KEYS = {
    "device_fingerprint": "risk.factors.device_fingerprint.enabled",
    "velocity": "risk.factors.velocity.enabled",
    "choice_pattern": "risk.factors.choice_pattern.enabled",
    "account_correlation": "risk.factors.account_correlation.enabled",
}

RISK_LEVEL_CUTOFFS = (
    (85.0, "CRITICAL"),
    (70.0, "HIGH"),
    (40.0, "MEDIUM"),
)

DEFAULT_THRESHOLD = 75.0


@dataclass
class PlayerHistory:
    fingerprints: list[str | None] = field(default_factory=list)
    timestamps: list[datetime] = field(default_factory=list)
    amounts: list[float] = field(default_factory=list)
    related_player_ids: list[str] = field(default_factory=list)


@dataclass
class ScoreResult:
    score: float
    risk_level: str
    factors: dict[str, float]
    threshold: float
    quarantine_triggered: bool


def _risk_level(score: float) -> str:
    for cutoff, level in RISK_LEVEL_CUTOFFS:
        if score >= cutoff:
            return level
    return "LOW"


def compute_risk_score(
    player_id: str,
    device_fingerprint_value: str | None,
    occurred_at: datetime,
    amount: float | None,
    history: PlayerHistory,
    flags: dict[str, dict],
) -> ScoreResult:
    raw_scores = {
        "device_fingerprint": device_fingerprint.score(device_fingerprint_value, history.fingerprints),
        "velocity": velocity.score(occurred_at, history.timestamps),
        "choice_pattern": choice_pattern.score(amount, history.amounts),
        "account_correlation": account_correlation.score(history.related_player_ids, player_id),
    }

    enabled_weights: dict[str, float] = {}
    for name, flag_key in FACTOR_FLAG_KEYS.items():
        flag = flags.get(flag_key, {"enabled": True, "weight": 0.25})
        if flag.get("enabled", True):
            enabled_weights[name] = float(flag.get("weight", 0.25))

    total_weight = sum(enabled_weights.values()) or 1.0
    weighted_score = sum(
        raw_scores[name] * (weight / total_weight) for name, weight in enabled_weights.items()
    )
    weighted_score = round(min(100.0, weighted_score), 2)

    threshold = float(flags.get("risk.threshold.quarantine", {"value": DEFAULT_THRESHOLD}).get("value", DEFAULT_THRESHOLD))

    return ScoreResult(
        score=weighted_score,
        risk_level=_risk_level(weighted_score),
        factors={name: round(raw_scores[name], 2) for name in FACTOR_FLAG_KEYS},
        threshold=threshold,
        quarantine_triggered=weighted_score >= threshold,
    )
