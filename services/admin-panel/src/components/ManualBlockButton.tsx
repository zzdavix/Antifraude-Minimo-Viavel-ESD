import { useState } from 'react'
import { manualBlockCase } from '../api/commands'

interface Props {
  caseId: string
  disabled?: boolean
  onConfirmed: () => void
}

export function ManualBlockButton({ caseId, disabled, onConfirmed }: Props) {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleClick() {
    const analyst = window.prompt('Seu nome (analista):', 'davi.barros')
    if (!analyst) return
    const notes = window.prompt(
      'Como o jogador foi bloqueado? (canal usado)',
      'bloqueado manualmente via painel interno da plataforma',
    )
    if (!notes) return

    setLoading(true)
    setError(null)
    try {
      await manualBlockCase(caseId, analyst, notes)
      onConfirmed()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'erro desconhecido')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <button
        type="button"
        onClick={handleClick}
        disabled={disabled || loading}
        className="rounded-md bg-amber-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-amber-500 disabled:cursor-not-allowed disabled:opacity-50"
      >
        {loading ? 'Confirmando...' : 'Confirmar bloqueio manual'}
      </button>
      {error && <p className="mt-1 text-xs text-red-600">{error}</p>}
    </div>
  )
}
