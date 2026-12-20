import type { Batch } from '@/api/types'
import { Button } from '@/components/ui/Button'
import { Table, type Column } from '@/components/ui/Table'
import { formatDate } from '@/lib/format'
import { ExpiryBadge } from './ExpiryBadge'

interface BatchTableProps {
  batches: Batch[]
  branchNames?: Map<number, string> // pass to show a Branch column
  onWriteOff?: (batch: Batch) => void // pass to show the Write off button
}

export function BatchTable({ batches, branchNames, onWriteOff }: BatchTableProps) {
  const columns: Column<Batch>[] = [
    { key: 'product', header: 'Product', cell: (b) => b.product_name },
    ...(branchNames ? [{ key: 'branch', header: 'Branch', cell: (b: Batch) => branchNames.get(b.branch_id) ?? b.branch_id }] : []),
    { key: 'qty', header: 'In stock', align: 'right', cell: (b) => `${b.quantity} of ${b.initial_quantity}` },
    { key: 'expiry', header: 'Expiry date', cell: (b) => formatDate(b.expiry_date) },
    { key: 'tier', header: 'Time left', cell: (b) => <ExpiryBadge tier={b.tier} days={b.days_to_expiry} /> },
    ...(onWriteOff
      ? [
          {
            key: 'actions',
            header: '',
            align: 'right' as const,
            cell: (b: Batch) => (
              <Button variant="secondary" className="btn-small" onClick={() => onWriteOff(b)}>
                Write off
              </Button>
            ),
          },
        ]
      : []),
  ]
  return <Table columns={columns} rows={batches} rowKey={(b) => b.id} empty="No batches." />
}
