def score(current_fingerprint: str | None, recent_fingerprints: list[str | None]) -> float:
    if not current_fingerprint:
        return 0.0
    distinct = {fp for fp in recent_fingerprints if fp} | {current_fingerprint}
    if len(distinct) <= 1:
        return 0.0
    return min(100.0, (len(distinct) - 1) * 25.0)
