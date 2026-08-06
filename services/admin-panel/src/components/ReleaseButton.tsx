import { useState } from 'react'
import { releaseCase } from '../api/commands'

interface Props {
  caseId: string
  disabled?: boolean
  onReleased: () => void
}

export function ReleaseButton({ caseId, disabled, onReleased }: Props) {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleClick() {
    const analyst = window.prompt('Seu nome (analista):', 'davi.barros')
    if (!analyst) return
    const reason = window.prompt('Motivo da liberação:', 'falso positivo, revisado manualmente')
    if (!reason) return

    setLoading(true)
    setError(null)
    try {
      await releaseCase(caseId, analyst, reason)
      onReleased()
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
        className="rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-50"
      >
        {loading ? 'Liberando...' : 'Liberar jogador'}
      </button>
      {error && <p className="mt-1 text-xs text-red-600">{error}</p>}
    </div>
  )
}
