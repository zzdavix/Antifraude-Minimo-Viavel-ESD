import { useEffect, useState } from 'react'
import { getPlatformBackendState, setChaosMode, type ChaosMode } from '../api/platformBackendClient'
import {
  runBotScenario,
  runCollusionScenario,
  runMultiAccountScenario,
  runMultiDeviceScenario,
  type ScenarioStep,
} from '../lib/scenarios'

interface ScenarioDef {
  key: string
  label: string
  description: string
  run: () => AsyncGenerator<ScenarioStep>
}

const SCENARIOS: ScenarioDef[] = [
  {
    key: 'bot',
    label: 'Bot',
    description: 'device fingerprint rotativo + alta velocidade + apostas idênticas',
    run: runBotScenario,
  },
  {
    key: 'multi_account',
    label: 'Multi-conta',
    description: '5 contas logando do mesmo device/IP',
    run: runMultiAccountScenario,
  },
  {
    key: 'collusion',
    label: 'Conluio coordenado',
    description: 'grupo de 5 contas, IP + pool de devices compartilhados',
    run: runCollusionScenario,
  },
  {
    key: 'multi_device',
    label: 'Multi-dispositivo',
    description: '1 jogador alternando device fingerprint a cada aposta',
    run: runMultiDeviceScenario,
  },
]

const RISK_COLOR: Record<string, string> = {
  LOW: 'text-green-700',
  MEDIUM: 'text-yellow-700',
  HIGH: 'text-orange-700',
  CRITICAL: 'text-red-700',
}

// Espera o pipeline assíncrono (outbox -> stream -> SAGA) processar o último
// caso antes de restaurar o backend externo — resetar cedo demais faz o
// último jogador do cenário ser bloqueado com sucesso em vez de falhar.
const POST_SCENARIO_SETTLE_MS = 3000

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

interface Props {
  onCaseLikely?: () => void
}

export function ScenarioRunner({ onCaseLikely }: Props) {
  const [runningKey, setRunningKey] = useState<string | null>(null)
  const [steps, setSteps] = useState<ScenarioStep[]>([])
  const [outcome, setOutcome] = useState<'triggered' | 'not-triggered' | 'error' | null>(null)
  const [simulateFailure, setSimulateFailure] = useState(false)
  const [chaosMode, setChaosModeState] = useState<ChaosMode | null>(null)
  const [phase, setPhase] = useState<'running-scenario' | 'restoring-backend' | null>(null)

  useEffect(() => {
    getPlatformBackendState()
      .then((state) => setChaosModeState(state.chaos_mode))
      .catch(() => setChaosModeState(null))
  }, [])

  async function handleRun(scenario: ScenarioDef) {
    setRunningKey(scenario.key)
    setSteps([])
    setOutcome(null)
    let triggered = false

    try {
      if (simulateFailure) {
        await setChaosMode('fail_all')
        setChaosModeState('fail_all')
      }

      setPhase('running-scenario')
      for await (const step of scenario.run()) {
        setSteps((prev) => [...prev, step])
        if (step.result.quarantine_triggered) triggered = true
      }

      if (simulateFailure) {
        setPhase('restoring-backend')
        await sleep(POST_SCENARIO_SETTLE_MS)
        await setChaosMode('normal')
        setChaosModeState('normal')
      }

      setOutcome(triggered ? 'triggered' : 'not-triggered')
      if (triggered) onCaseLikely?.()
    } catch {
      setOutcome('error')
      if (simulateFailure) {
        // nunca deixa o backend externo travado em modo de falha se algo der errado
        await setChaosMode('normal').catch(() => undefined)
        setChaosModeState('normal')
      }
    } finally {
      setPhase(null)
      setRunningKey(null)
    }
  }

  return (
    <div className="mt-4 rounded-md border border-gray-200 bg-white p-4">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-gray-500">Executar cenário</h2>
        {chaosMode && (
          <span
            className={`rounded-full px-2 py-0.5 text-xs font-medium ${
              chaosMode === 'normal' ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
            }`}
          >
            Backend da Plataforma: {chaosMode === 'normal' ? 'normal' : `em falha (${chaosMode})`}
          </span>
        )}
      </div>

      <label className="mt-3 flex items-center gap-2 text-sm text-gray-700">
        <input
          type="checkbox"
          checked={simulateFailure}
          onChange={(event) => setSimulateFailure(event.target.checked)}
          disabled={runningKey !== null}
        />
        Simular falha do Backend da Plataforma durante o cenário (testa Circuit Breaker + compensação)
      </label>

      <div className="mt-2 flex flex-wrap gap-2">
        {SCENARIOS.map((scenario) => (
          <button
            key={scenario.key}
            type="button"
            title={scenario.description}
            onClick={() => handleRun(scenario)}
            disabled={runningKey !== null}
            className="rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {runningKey === scenario.key ? 'Rodando...' : scenario.label}
          </button>
        ))}
      </div>

      {phase === 'restoring-backend' && (
        <p className="mt-2 text-xs text-gray-500">Aguardando a SAGA processar antes de restaurar o backend...</p>
      )}

      {steps.length > 0 && (
        <div className="mt-3 max-h-56 overflow-y-auto rounded-md bg-gray-50 p-3 font-mono text-xs">
          {steps.map((step, index) => (
            <div key={`${step.playerId}-${index}`}>
              {step.label} <span className="text-gray-500">{step.playerId}</span>: score=
              {step.result.score.toFixed(1)} risk=
              <span className={RISK_COLOR[step.result.risk_level] ?? ''}>{step.result.risk_level}</span>{' '}
              quarantine={String(step.result.quarantine_triggered)}
            </div>
          ))}
        </div>
      )}

      {outcome === 'triggered' && (
        <p className="mt-2 text-sm text-red-600">
          Quarentena acionada — o caso aparece na fila abaixo em poucos segundos
          {simulateFailure ? ' (deve terminar COMPENSATED, já que a falha estava ativa).' : '.'}
        </p>
      )}
      {outcome === 'not-triggered' && (
        <p className="mt-2 text-sm text-gray-500">Cenário concluído sem cruzar o threshold.</p>
      )}
      {outcome === 'error' && (
        <p className="mt-2 text-sm text-red-600">
          Erro ao rodar o cenário — confira se os serviços estão no ar.
        </p>
      )}
    </div>
  )
}
