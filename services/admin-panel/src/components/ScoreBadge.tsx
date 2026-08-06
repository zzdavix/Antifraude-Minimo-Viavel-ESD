interface Props {
  score: number
}

function bandFor(score: number) {
  if (score >= 85) return { label: 'CRITICAL', classes: 'bg-red-100 text-red-800 border-red-300' }
  if (score >= 70) return { label: 'HIGH', classes: 'bg-orange-100 text-orange-800 border-orange-300' }
  if (score >= 40) return { label: 'MEDIUM', classes: 'bg-yellow-100 text-yellow-800 border-yellow-300' }
  return { label: 'LOW', classes: 'bg-green-100 text-green-800 border-green-300' }
}

export function ScoreBadge({ score }: Props) {
  const band = bandFor(score)
  return (
    <span className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium ${band.classes}`}>
      {score.toFixed(1)} · {band.label}
    </span>
  )
}
