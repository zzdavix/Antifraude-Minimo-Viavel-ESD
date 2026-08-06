import os

import httpx

SCORING_API_URL = os.environ.get("SCORING_API_URL", "http://localhost:8001")
API_KEY = os.environ.get("API_KEY", "dev-local-key")


def send_event(player_id: str, event_type: str, payload: dict) -> dict:
    response = httpx.post(
        f"{SCORING_API_URL}/api/v1/events",
        json={"player_id": player_id, "event_type": event_type, "payload": payload},
        headers={"X-Api-Key": API_KEY},
        timeout=5.0,
    )
    response.raise_for_status()
    return response.json()
