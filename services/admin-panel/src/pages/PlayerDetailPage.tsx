import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { getCase, type QuarantineCase } from '../api/queries'
import { ScoreBadge } from '../components/ScoreBadge'
import { SagaTimeline } from '../components/SagaTimeline'
import { ReleaseButton } from '../components/ReleaseButton'
import { ManualBlockButton } from '../components/ManualBlockButton'

export function PlayerDetailPage() {
  const { caseId } = useParams<{ caseId: string }>()
  const [quarantineCase, setQuarantineCase] = useState<QuarantineCase | null>(null)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(() => {
    if (!caseId) return
    getCase(caseId)
      .then(setQuarantineCase)
      .catch((err) => setError(err instanceof Error ? err.message : 'erro desconhecido'))
  }, [caseId])

  useEffect(() => {
    load()
  }, [load])

  if (error) {
    return <p className="p-6 text-sm text-red-600">{error}</p>
  }
  if (!quarantineCase) {
    return <p className="p-6 text-sm text-gray-500">Carregando...</p>
  }

  const canRelease = ['BLOCKED', 'COMPENSATED', 'MANUALLY_BLOCKED'].includes(quarantineCase.status)
  const canManualBlock = quarantineCase.status === 'COMPENSATED'

  return (
    <div className="mx-auto max-w-3xl p-6">
      <Link to="/" className="text-sm text-indigo-600 hover:underline">
        &larr; voltar para a fila
      </Link>

      <div className="mt-4 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-gray-900">{quarantineCase.player_id}</h1>
          <p className="text-sm text-gray-500">Caso {quarantineCase.case_id}</p>
        </div>
        <ScoreBadge score={quarantineCase.score_at_trigger} />
      </div>

      <dl className="mt-4 grid grid-cols-2 gap-3 text-sm">
        <div>
          <dt className="text-gray-500">Status</dt>
          <dd className="font-medium text-gray-900">{quarantineCase.status}</dd>
        </div>
        <div>
          <dt className="text-gray-500">Motivo</dt>
          <dd className="font-medium text-gray-900">{quarantineCase.reason}</dd>
        </div>
        <div>
          <dt className="text-gray-500">Aberto em</dt>
          <dd className="font-medium text-gray-900">{new Date(quarantineCase.opened_at).toLocaleString()}</dd>
        </div>
        <div>
          <dt className="text-gray-500">Fechado em</dt>
          <dd className="font-medium text-gray-900">
            {quarantineCase.closed_at ? new Date(quarantineCase.closed_at).toLocaleString() : '—'}
          </dd>
        </div>
      </dl>

      {quarantineCase.released_by && (
        <p className="mt-2 text-sm text-gray-600">
          Liberado por <strong>{quarantineCase.released_by}</strong>: {quarantineCase.released_reason}
        </p>
      )}

      {canManualBlock && (
        <div className="mt-4 rounded-md border border-amber-300 bg-amber-50 p-3">
          <p className="text-sm font-medium text-amber-900">Aguardando bloqueio manual</p>
          <p className="mt-1 text-sm text-amber-800">
            O bloqueio automático falhou (Backend da Plataforma indisponível) e a SAGA compensou —
            a marcação interna de quarentena foi revertida. Se você já bloqueou o jogador por outro
            canal, confirme abaixo para fechar o caso.
          </p>
        </div>
      )}

      <div className="mt-6">
        <h2 className="text-lg font-semibold text-gray-900">Linha do tempo da SAGA</h2>
        <div className="mt-2">
          <SagaTimeline steps={quarantineCase.saga_state} />
        </div>
      </div>

      <div className="mt-6 flex gap-2">
        {canManualBlock && <ManualBlockButton caseId={quarantineCase.case_id} onConfirmed={load} />}
        {canRelease && <ReleaseButton caseId={quarantineCase.case_id} onReleased={load} />}
      </div>
    </div>
  )
}
