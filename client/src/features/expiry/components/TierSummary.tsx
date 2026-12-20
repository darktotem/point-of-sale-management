import type { TierCount } from '@/api/types'

type AlertTier = 'yellow' | 'orange' | 'red'

const LABELS: Record<AlertTier, string> = { red: 'Expired', orange: 'Expires within a week', yellow: 'Expires soon' }

interface TierSummaryProps {
  counts: Record<AlertTier, TierCount>
  active: AlertTier | null
  onSelect: (tier: AlertTier | null) => void
}

/** Three tiles. Click one to filter the list; click again to clear. */
export function TierSummary({ counts, active, onSelect }: TierSummaryProps) {
  return (
    <div className="stats">
      {(['red', 'orange', 'yellow'] as const).map((tier) => (
        <button key={tier} type="button" className="stat" aria-pressed={active === tier} onClick={() => onSelect(active === tier ? null : tier)}>
          <div className="stat-label">{LABELS[tier]}</div>
          <div className="stat-value">{counts[tier].batches} batches</div>
          <div className="stat-label">{counts[tier].units} units</div>
        </button>
      ))}
    </div>
  )
}
