const PLATFORM_BACKEND_URL = import.meta.env.VITE_PLATFORM_BACKEND_URL ?? 'http://localhost:8003'

export type ChaosMode = 'normal' | 'fail_all' | 'timeout' | 'intermittent'

export interface PlatformBackendState {
  chaos_mode: ChaosMode
  restrictions: Record<string, string>
}

export async function setChaosMode(mode: ChaosMode): Promise<void> {
  const response = await fetch(`${PLATFORM_BACKEND_URL}/admin/chaos`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ mode }),
  })
  if (!response.ok) {
    throw new Error(`POST /admin/chaos falhou: ${response.status}`)
  }
}

export async function getPlatformBackendState(): Promise<PlatformBackendState> {
  const response = await fetch(`${PLATFORM_BACKEND_URL}/admin/state`)
  if (!response.ok) {
    throw new Error(`GET /admin/state falhou: ${response.status}`)
  }
  return response.json() as Promise<PlatformBackendState>
}
