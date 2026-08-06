import { useCallback, useEffect, useState } from 'react'
import { updateFlag } from '../api/commands'
import { getFlags, type FeatureFlagValue, type FeatureFlags } from '../api/queries'

const FACTOR_LABELS: Record<string, string> = {
  'risk.factors.device_fingerprint.enabled': 'Device Fingerprint',
  'risk.factors.velocity.enabled': 'Velocidade de Ação',
  'risk.factors.choice_pattern.enabled': 'Padrão de Escolhas',
  'risk.factors.account_correlation.enabled': 'Correlação entre Contas',
}

const THRESHOLD_KEY = 'risk.threshold.quarantine'

const ANALYST_NAME = 'analista-painel'

export function FeatureFlagsPage() {
  const [flags, setFlags] = useState<FeatureFlags>({})
  const [isInitialLoad, setIsInitialLoad] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [savingKey, setSavingKey] = useState<string | null>(null)
  const [thresholdDraft, setThresholdDraft] = useState('')

  const load = useCallback(() => {
    getFlags()
      .then((data) => {
        setFlags(data)
        setError(null)
        setThresholdDraft(String(data[THRESHOLD_KEY]?.value ?? ''))
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'erro desconhecido'))
      .finally(() => setIsInitialLoad(false))
  }, [])

  useEffect(() => {
    load()
  }, [load])

  async function handleToggle(key: string, current: FeatureFlagValue) {
    setSavingKey(key)
    setError(null)
    try {
      await updateFlag(key, { ...current, enabled: !current.enabled }, ANALYST_NAME)
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'erro ao salvar flag')
    } finally {
      setSavingKey(null)
    }
  }

  async function handleSaveThreshold() {
    const parsed = Number(thresholdDraft)
    if (Number.isNaN(parsed)) {
      setError('threshold precisa ser um número')
      return
    }
    setSavingKey(THRESHOLD_KEY)
    setError(null)
    try {
      await updateFlag(THRESHOLD_KEY, { value: parsed }, ANALYST_NAME)
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'erro ao salvar threshold')
    } finally {
      setSavingKey(null)
    }
  }

  const factorEntries = Object.entries(FACTOR_LABELS).filter(([key]) => key in flags)

  return (
    <div className="mx-auto max-w-3xl p-6">
      <h1 className="text-2xl font-semibold text-gray-900">Feature Flags</h1>
      <p className="mt-1 text-sm text-gray-500">
        Liga/desliga os fatores de risco e ajusta o threshold de quarentena sem novo deploy —
        muda em tempo real no <code>scoring-service</code> (cache de 5s).
      </p>

      {error && <p className="mt-4 text-sm text-red-600">{error}</p>}

      {isInitialLoad ? (
        <p className="mt-4 text-sm text-gray-500">Carregando...</p>
      ) : (
        <div className="mt-6 space-y-6">
          <section>
            <h2 className="text-sm font-semibold uppercase tracking-wide text-gray-500">
              Threshold de quarentena
            </h2>
            <div className="mt-2 flex items-center gap-2">
              <input
                type="number"
                min={0}
                max={100}
                value={thresholdDraft}
                onChange={(event) => setThresholdDraft(event.target.value)}
                className="w-24 rounded-md border border-gray-300 px-2 py-1 text-sm"
              />
              <button
                type="button"
                onClick={handleSaveThreshold}
                disabled={savingKey === THRESHOLD_KEY}
                className="rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {savingKey === THRESHOLD_KEY ? 'Salvando...' : 'Salvar'}
              </button>
              <span className="text-xs text-gray-500">
                score ≥ threshold aciona a SAGA de quarentena (padrão: 75)
              </span>
            </div>
          </section>

          <section>
            <h2 className="text-sm font-semibold uppercase tracking-wide text-gray-500">
              Fatores de risco
            </h2>
            <div className="mt-2 divide-y divide-gray-100 rounded-md border border-gray-200">
              {factorEntries.map(([key, label]) => {
                const flag = flags[key]
                const enabled = flag?.enabled ?? false
                return (
                  <div key={key} className="flex items-center justify-between px-4 py-3">
                    <div>
                      <p className="text-sm font-medium text-gray-900">{label}</p>
                      <p className="text-xs text-gray-500">
                        peso {flag?.weight ?? '—'} · <code>{key}</code>
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => handleToggle(key, flag)}
                      disabled={savingKey === key}
                      className={`rounded-full px-3 py-1 text-xs font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${
                        enabled ? 'bg-green-100 text-green-800 hover:bg-green-200' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                      }`}
                    >
                      {savingKey === key ? 'Salvando...' : enabled ? 'Ativado' : 'Desativado'}
                    </button>
                  </div>
                )
              })}
            </div>
          </section>
        </div>
      )}
    </div>
  )
}
