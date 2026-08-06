from datetime import datetime


def score(
    occurred_at: datetime,
    recent_timestamps: list[datetime],
    window_seconds: int = 60,
    burst_threshold: int = 5,
) -> float:
    window_start = occurred_at.timestamp() - window_seconds
    count_in_window = sum(1 for ts in recent_timestamps if ts.timestamp() >= window_start) + 1
    if count_in_window <= burst_threshold:
        return 0.0
    excess = count_in_window - burst_threshold
    return min(100.0, excess * 15.0)
