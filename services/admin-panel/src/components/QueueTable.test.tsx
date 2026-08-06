import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import { QueueTable } from './QueueTable'
import type { QuarantineCase } from '../api/queries'

const SAMPLE_CASE: QuarantineCase = {
  case_id: 'case-1',
  player_id: 'player_bot_42',
  status: 'BLOCKED',
  score_at_trigger: 91.2,
  reason: 'RISK_THRESHOLD_EXCEEDED',
  saga_state: [],
  opened_at: '2026-08-06T12:00:00Z',
  closed_at: null,
  released_by: null,
  released_reason: null,
}

describe('QueueTable', () => {
  it('shows an empty state when there are no cases', () => {
    render(
      <MemoryRouter>
        <QueueTable cases={[]} />
      </MemoryRouter>,
    )
    expect(screen.getByText(/nenhum caso na fila/i)).toBeInTheDocument()
  })

  it('renders a row per case with player, score and status', () => {
    render(
      <MemoryRouter>
        <QueueTable cases={[SAMPLE_CASE]} />
      </MemoryRouter>,
    )
    expect(screen.getByText('player_bot_42')).toBeInTheDocument()
    expect(screen.getByText(/91\.2/)).toBeInTheDocument()
    expect(screen.getByText('BLOCKED')).toBeInTheDocument()
  })
})
