"""Cenário: multi-conta — várias contas usando o mesmo device fingerprint/IP
em uma janela curta. Espera-se o fator account_correlation elevar o score das
últimas contas do grupo (a 1ª conta ainda não tem "relacionadas" no histórico).

Uso: python multi_account_scenario.py
Requer: scoring-service em SCORING_API_URL (default http://localhost:8001)
"""

from _client import send_event

SHARED_FINGERPRINT = "fp_shared_device_01"
SHARED_IP = "203.0.113.50"


def run() -> None:
    for i in range(1, 6):
        player_id = f"multiacc_player_{i:02d}"
        result = send_event(player_id, "LOGIN", {"device_fingerprint": SHARED_FINGERPRINT, "ip": SHARED_IP})
        print(
            f"{player_id}: score={result['score']} risk={result['risk_level']} "
            f"quarantine={result['quarantine_triggered']} factors={result['factors']}"
        )


if __name__ == "__main__":
    run()
