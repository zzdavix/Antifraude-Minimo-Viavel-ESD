const SCORING_API_URL = import.meta.env.VITE_SCORING_API_URL ?? 'http://localhost:8001'
const API_KEY = import.meta.env.VITE_SCORING_API_KEY ?? 'dev-local-key'

export interface ScoreResult {
  event_id: string
  player_id: string
  score: number
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL'
  factors: Record<string, number>
  threshold: number
  quarantine_triggered: boolean
}

export async function sendEvent(
  playerId: string,
  eventType: string,
  payload: Record<string, unknown>,
): Promise<ScoreResult> {
  const response = await fetch(`${SCORING_API_URL}/api/v1/events`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Api-Key': API_KEY },
    body: JSON.stringify({ player_id: playerId, event_type: eventType, payload }),
  })
  if (!response.ok) {
    throw new Error(`POST /api/v1/events falhou: ${response.status}`)
  }
  return response.json() as Promise<ScoreResult>
}
