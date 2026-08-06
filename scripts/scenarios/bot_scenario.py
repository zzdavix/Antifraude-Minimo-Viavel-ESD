"""Cenário: bot — alta velocidade de ações, apostas com valores idênticos
(padrão não-humano) e rotação por um pool pequeno de device fingerprints
(farm de emuladores). Espera-se score alto combinando os fatores velocity +
choice_pattern + device_fingerprint, cruzando o threshold de quarentena.

Uso: python bot_scenario.py [player_id]
Requer: scoring-service em SCORING_API_URL (default http://localhost:8001)
"""

import sys
import time

from _client import send_event

FINGERPRINT_POOL = [f"fp_bot_farm_{i:02d}" for i in range(1, 6)]


def run(player_id: str = "bot_player_01") -> None:
    for i in range(1, 13):
        result = send_event(
            player_id,
            "BET_PLACED",
            {"device_fingerprint": FINGERPRINT_POOL[i % len(FINGERPRINT_POOL)], "amount": 10.0, "session_id": "s1"},
        )
        print(
            f"[{i:02d}] score={result['score']} risk={result['risk_level']} "
            f"quarantine={result['quarantine_triggered']}"
        )
        if result["quarantine_triggered"]:
            print("Quarentena acionada — parando cenário.")
            break
        time.sleep(0.2)


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "bot_player_01")
