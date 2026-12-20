import { useState } from 'react'
import type { Movement } from '@/api/types'
import { PageHeader } from '@/components/common/PageHeader'
import { Pagination } from '@/components/common/Pagination'
import { Alert } from '@/components/ui/Alert'
import { Card } from '@/components/ui/Card'
import { Select } from '@/components/ui/Select'
import { Spinner } from '@/components/ui/Spinner'
import { Table, type Column } from '@/components/ui/Table'
import { useBranchNames } from '@/hooks/useBranchNames'
import { useBranchScope } from '@/hooks/useBranchScope'
import { MOVEMENT_LABELS } from '@/lib/constants'
import { errorMessage } from '@/lib/errors'
import { formatDateTime } from '@/lib/format'
import { StockTabs } from './components/StockTabs'
import { useMovements } from './hooks/useStock'

export function MovementsPage() {
  const { canSwitch, branchId, queryBranchId } = useBranchScope()
  const branchNames = useBranchNames()
  const [type, setType] = useState('')
  const [page, setPage] = useState(1)

  const { data, isPending, error } = useMovements({ page, per_page: 25, branch_id: queryBranchId, movement_type: type || undefined })

  const columns: Column<Movement>[] = [
    { key: 'when', header: 'When', cell: (m) => formatDateTime(m.created_at) },
    ...(canSwitch && branchId === null ? [{ key: 'branch', header: 'Branch', cell: (m: Movement) => branchNames.get(m.branch_id) ?? '—' }] : []),
    { key: 'product', header: 'Product', cell: (m) => m.product_name },
    { key: 'type', header: 'What happened', cell: (m) => MOVEMENT_LABELS[m.movement_type] ?? m.movement_type },
    { key: 'change', header: 'Units', align: 'right', cell: (m) => (m.quantity_change > 0 ? `+${m.quantity_change}` : m.quantity_change) },
    { key: 'who', header: 'By', cell: (m) => m.user_name },
    { key: 'note', header: 'Note', cell: (m) => (m.sale_id ? `Sale #${m.sale_id}` : (m.reason ?? '')) },
  ]

  return (
    <div className="stack">
      <PageHeader title="Stock" />
      <StockTabs />
      <Card>
        <div className="toolbar">
          <Select
            label="Show"
            value={type}
            onChange={(e) => {
              setType(e.target.value)
              setPage(1)
            }}
          >
            <option value="">Everything</option>
            {Object.entries(MOVEMENT_LABELS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </Select>
        </div>
      </Card>
      {error && <Alert>{errorMessage(error)}</Alert>}
      {isPending ? (
        <Spinner />
      ) : (
        data && (
          <Card flush>
            <Table columns={columns} rows={data.items} rowKey={(m) => m.id} empty="No stock movements yet." />
            <Pagination page={data.page} pages={data.pages} onChange={setPage} />
          </Card>
        )
      )}
    </div>
  )
}
