import { request } from './client'

export interface SagaStep {
  step: string
  status: string
  at: string
  detail: string
}

export interface QuarantineCase {
  case_id: string
  player_id: string
  status: 'PENDING_BLOCK' | 'BLOCKED' | 'COMPENSATED' | 'MANUALLY_BLOCKED' | 'RELEASED'
  score_at_trigger: number
  reason: string
  saga_state: SagaStep[]
  opened_at: string
  closed_at: string | null
  released_by: string | null
  released_reason: string | null
}

export function getQueue(status?: string): Promise<QuarantineCase[]> {
  const query = status ? `?status=${encodeURIComponent(status)}` : ''
  return request<QuarantineCase[]>(`/api/v1/quarantine/queue${query}`)
}

export function getCase(caseId: string): Promise<QuarantineCase> {
  return request<QuarantineCase>(`/api/v1/quarantine/${caseId}`)
}

export interface FeatureFlagValue {
  value?: number
  enabled?: boolean
  weight?: number
}

export type FeatureFlags = Record<string, FeatureFlagValue>

export function getFlags(): Promise<FeatureFlags> {
  return request<FeatureFlags>('/api/v1/flags')
}
