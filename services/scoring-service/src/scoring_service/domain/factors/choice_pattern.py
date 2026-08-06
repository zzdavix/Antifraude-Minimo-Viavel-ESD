import statistics


def score(current_amount: float | None, recent_amounts: list[float]) -> float:
    amounts = list(recent_amounts)
    if current_amount is not None:
        amounts.append(current_amount)
    if len(amounts) < 4:
        return 0.0

    mean = statistics.fmean(amounts)
    if mean == 0:
        return 0.0

    coefficient_of_variation = statistics.pstdev(amounts) / mean
    if coefficient_of_variation >= 0.15:
        return 0.0
    return min(100.0, (0.15 - coefficient_of_variation) / 0.15 * 100.0)
