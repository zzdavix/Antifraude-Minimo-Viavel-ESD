def score(related_player_ids: list[str], self_player_id: str) -> float:
    others = {pid for pid in related_player_ids if pid and pid != self_player_id}
    if not others:
        return 0.0
    return min(100.0, len(others) * 30.0)
