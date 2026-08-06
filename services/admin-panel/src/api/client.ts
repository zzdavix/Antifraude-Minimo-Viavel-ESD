const QUARANTINE_API_URL = import.meta.env.VITE_QUARANTINE_API_URL ?? 'http://localhost:8002'

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${QUARANTINE_API_URL}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
  if (!response.ok) {
    throw new Error(`${init?.method ?? 'GET'} ${path} failed: ${response.status}`)
  }
  return response.json() as Promise<T>
}
