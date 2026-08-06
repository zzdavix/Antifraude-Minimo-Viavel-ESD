import { Link } from 'react-router-dom'
import type { QuarantineCase } from '../api/queries'
import { ScoreBadge } from './ScoreBadge'

interface Props {
  cases: QuarantineCase[]
}

const statusClasses: Record<string, string> = {
  PENDING_BLOCK: 'bg-gray-100 text-gray-800',
  BLOCKED: 'bg-red-100 text-red-800',
  COMPENSATED: 'bg-amber-100 text-amber-800',
  MANUALLY_BLOCKED: 'bg-blue-100 text-blue-800',
  RELEASED: 'bg-green-100 text-green-800',
}

const STATUS_LABELS: Record<string, string> = {
  COMPENSATED: 'COMPENSATED (aguarda ação)',
}

export function QueueTable({ cases }: Props) {
  if (cases.length === 0) {
    return <p className="text-sm text-gray-500">Nenhum caso na fila.</p>
  }

  return (
    <table className="min-w-full divide-y divide-gray-200 text-sm">
      <thead>
        <tr className="text-left text-xs font-semibold uppercase text-gray-500">
          <th className="py-2 pr-4">Jogador</th>
          <th className="py-2 pr-4">Score</th>
          <th className="py-2 pr-4">Status</th>
          <th className="py-2 pr-4">Aberto em</th>
          <th className="py-2 pr-4"></th>
        </tr>
      </thead>
      <tbody className="divide-y divide-gray-100">
        {cases.map((quarantineCase) => (
          <tr key={quarantineCase.case_id}>
            <td className="py-2 pr-4 font-medium text-gray-900">{quarantineCase.player_id}</td>
            <td className="py-2 pr-4">
              <ScoreBadge score={quarantineCase.score_at_trigger} />
            </td>
            <td className="py-2 pr-4">
              <span
                className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                  statusClasses[quarantineCase.status] ?? 'bg-gray-100 text-gray-800'
                }`}
              >
                {STATUS_LABELS[quarantineCase.status] ?? quarantineCase.status}
              </span>
            </td>
            <td className="py-2 pr-4 text-gray-500">{new Date(quarantineCase.opened_at).toLocaleString()}</td>
            <td className="py-2 pr-4">
              <Link to={`/cases/${quarantineCase.case_id}`} className="text-indigo-600 hover:underline">
                ver detalhes
              </Link>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
