import type { SaleStatus } from '@/api/types'
import { Badge } from '@/components/ui/Badge'

const MAP: Record<SaleStatus, { tone: 'green' | 'orange' | 'red'; label: string }> = {
  completed: { tone: 'green', label: 'Completed' },
  void_pending: { tone: 'orange', label: 'Void pending' },
  voided: { tone: 'red', label: 'Voided' },
}

export function SaleStatusBadge({ status }: { status: SaleStatus }) {
  return <Badge tone={MAP[status].tone}>{MAP[status].label}</Badge>
}
