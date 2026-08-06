import { request } from './client'

export function releaseCase(caseId: string, analyst: string, reason: string) {
  return request<{ case_id: string; status: string; released_at: string }>(
    `/api/v1/quarantine/${caseId}/release`,
    {
      method: 'POST',
      body: JSON.stringify({ analyst, reason }),
    },
  )
}
