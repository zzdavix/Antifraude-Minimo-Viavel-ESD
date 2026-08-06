"""Cenário: multi-dispositivo — um único jogador alterna entre muitos device
fingerprints diferentes em uma janela curta, apostando o mesmo valor toda vez
(indício de conta compartilhada/sequestrada, ou de um script automatizando
vários emuladores). Combina os fatores device_fingerprint + velocity +
choice_pattern e cruza o threshold de quarentena.

Uso: python multi_device_scenario.py [player_id]
Requer: scoring-service em SCORING_API_URL (default http://localhost:8001)
"""

import sys

from _client import send_event


def run(player_id: str = "multidevice_player_01") -> None:
    for i in range(1, 13):
        result = send_event(
            player_id,
            "BET_PLACED",
            {"device_fingerprint": f"fp_device_{i:02d}", "amount": 15.0},
        )
        print(
            f"[{i:02d}] score={result['score']} risk={result['risk_level']} "
            f"quarantine={result['quarantine_triggered']} factors={result['factors']}"
        )
        if result["quarantine_triggered"]:
            print("Quarentena acionada — parando cenário.")
            break


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "multidevice_player_01")
