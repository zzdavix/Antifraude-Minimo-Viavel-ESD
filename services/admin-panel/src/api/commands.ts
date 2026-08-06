import { request } from './client'
import type { FeatureFlagValue } from './queries'

export function releaseCase(caseId: string, analyst: string, reason: string) {
  return request<{ case_id: string; status: string; released_at: string }>(
    `/api/v1/quarantine/${caseId}/release`,
    {
      method: 'POST',
      body: JSON.stringify({ analyst, reason }),
    },
  )
}

export function manualBlockCase(caseId: string, analyst: string, notes: string) {
  return request<{ case_id: string; status: string; resolved_at: string }>(
    `/api/v1/quarantine/${caseId}/manual-block`,
    {
      method: 'POST',
      body: JSON.stringify({ analyst, notes }),
    },
  )
}

export function updateFlag(key: string, value: FeatureFlagValue, updatedBy: string) {
  return request<{ key: string; value: FeatureFlagValue; updated_by: string }>(
    `/api/v1/flags/${encodeURIComponent(key)}`,
    {
      method: 'PUT',
      body: JSON.stringify({ value, updated_by: updatedBy }),
    },
  )
}
