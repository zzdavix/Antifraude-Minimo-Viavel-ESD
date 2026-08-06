import { useCallback, useEffect, useState } from 'react'
import { getQueue, type QuarantineCase } from '../api/queries'
import { QueueTable } from '../components/QueueTable'
import { ScenarioRunner } from '../components/ScenarioRunner'

const STATUS_FILTERS = ['', 'PENDING_BLOCK', 'BLOCKED', 'COMPENSATED', 'MANUALLY_BLOCKED', 'RELEASED']

export function QuarantineQueuePage() {
  const [cases, setCases] = useState<QuarantineCase[]>([])
  const [status, setStatus] = useState('')
  const [isInitialLoad, setIsInitialLoad] = useState(true)
  const [error, setError] = useState<string | null>(null)

  // Só troca a tabela por "Carregando..." na primeira vez. Nos refreshes
  // automáticos seguintes, a tabela continua montada e só os dados mudam —
  // trocar o DOM inteiro a cada poll fazia a página voltar ao topo.
  const load = useCallback(() => {
    getQueue(status || undefined)
      .then((data) => {
        setCases(data)
        setError(null)
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'erro desconhecido'))
      .finally(() => setIsInitialLoad(false))
  }, [status])

  useEffect(() => {
    setIsInitialLoad(true)
    load()
    const interval = setInterval(load, 5000)
    return () => clearInterval(interval)
  }, [load])

  return (
    <div className="mx-auto max-w-5xl p-6">
      <h1 className="text-2xl font-semibold text-gray-900">Fila de Quarentena</h1>
      <p className="mt-1 text-sm text-gray-500">
        Motor de Antifraude — leitura via CQRS (read_model.quarantine_queue), atualiza a cada 5s.
      </p>

      <ScenarioRunner onCaseLikely={load} />

      <div className="mt-4 flex gap-2">
        {STATUS_FILTERS.map((filter) => (
          <button
            key={filter || 'ALL'}
            type="button"
            onClick={() => setStatus(filter)}
            className={`rounded-full px-3 py-1 text-xs font-medium ${
              status === filter ? 'bg-indigo-600 text-white' : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            }`}
          >
            {filter || 'TODOS'}
          </button>
        ))}
      </div>

      {error && <p className="mt-4 text-sm text-red-600">{error}</p>}
      {isInitialLoad ? (
        <p className="mt-4 text-sm text-gray-500">Carregando...</p>
      ) : (
        <div className="mt-4">
          <QueueTable cases={cases} />
        </div>
      )}
    </div>
  )
}
