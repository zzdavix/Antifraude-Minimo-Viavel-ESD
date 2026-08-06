"""Cenário: conluio coordenado — um grupo de contas, compartilhando IP e um
pool pequeno de device fingerprints (poucos emuladores controlando várias
contas), faz apostas com valores idênticos em rodadas sucessivas (indício de
acordo prévio entre jogadores). Combina account_correlation + choice_pattern
+ device_fingerprint + velocity e cruza o threshold de quarentena para os
últimos jogadores do grupo (que já acumularam mais histórico correlacionado).

Uso: python collusion_scenario.py
Requer: scoring-service em SCORING_API_URL (default http://localhost:8001)
"""

from _client import send_event

SHARED_IP = "198.51.100.20"
COLLUSION_AMOUNT = 25.0
DEVICE_POOL = ["fp_ring_device_01", "fp_ring_device_02", "fp_ring_device_03"]


def run() -> None:
    players = [f"collusion_player_{i:02d}" for i in range(1, 6)]
    for round_no in range(1, 7):
        for player_index, player_id in enumerate(players):
            fingerprint = DEVICE_POOL[(round_no + player_index) % len(DEVICE_POOL)]
            result = send_event(
                player_id,
                "BET_PLACED",
                {"device_fingerprint": fingerprint, "ip": SHARED_IP, "amount": COLLUSION_AMOUNT},
            )
            print(
                f"round={round_no} {player_id}: score={result['score']} "
                f"risk={result['risk_level']} quarantine={result['quarantine_triggered']}"
            )
            if result["quarantine_triggered"]:
                print(f"Quarentena acionada para {player_id} — parando cenário.")
                return


if __name__ == "__main__":
    run()
