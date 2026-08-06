import type { SagaStep } from '../api/queries'

interface Props {
  steps: SagaStep[]
}

const statusColor: Record<string, string> = {
  OK: 'bg-green-500',
  FAILED: 'bg-red-500',
}

export function SagaTimeline({ steps }: Props) {
  if (steps.length === 0) {
    return <p className="text-sm text-gray-500">Nenhum passo registrado ainda.</p>
  }

  return (
    <ol className="relative border-s border-gray-300 ps-4">
      {steps.map((step, index) => (
        <li key={`${step.step}-${index}`} className="relative mb-4 ms-2">
          <span
            className={`absolute -start-[21px] mt-1.5 h-3 w-3 rounded-full ${statusColor[step.status] ?? 'bg-gray-400'}`}
          />
          <p className="text-sm font-semibold text-gray-900">{step.step}</p>
          <p className="text-xs text-gray-500">{new Date(step.at).toLocaleString()}</p>
          <p className="text-sm text-gray-700">{step.detail}</p>
        </li>
      ))}
    </ol>
  )
}
