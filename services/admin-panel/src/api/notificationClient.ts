const NOTIFICATION_API_URL = import.meta.env.VITE_NOTIFICATION_API_URL ?? 'http://localhost:3000'

export interface NotificationRecord {
  notification_id: string
  type: 'QUARANTINE_ALERT' | 'MANUAL_REVIEW_REQUIRED'
  player_id: string
  case_id: string
  message: string
  occurred_at?: string
  status: 'SENT'
  received_at: string
}

export async function getNotifications(): Promise<NotificationRecord[]> {
  const response = await fetch(`${NOTIFICATION_API_URL}/api/v1/notifications`)
  if (!response.ok) {
    throw new Error(`GET /api/v1/notifications falhou: ${response.status}`)
  }
  return response.json() as Promise<NotificationRecord[]>
}
