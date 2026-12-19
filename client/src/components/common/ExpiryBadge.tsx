import type { ExpiryTier } from '@/api/types'
import { Badge } from '@/components/ui/Badge'

export function ExpiryBadge({ tier, days }: { tier: ExpiryTier; days: number | null }) {
  if (tier === 'none') return <Badge>No expiry</Badge>
  if (tier === 'red') return <Badge tone="red">Expired</Badge>
  const label = days === 0 ? 'Today' : `${days} day${days === 1 ? '' : 's'}`
  return <Badge tone={tier}>{label}</Badge>
}
