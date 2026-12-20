import { useState } from 'react'
import type { Batch } from '@/api/types'
import { PageHeader } from '@/components/common/PageHeader'
import { Alert } from '@/components/ui/Alert'
import { Card } from '@/components/ui/Card'
import { Table, type Column } from '@/components/ui/Table'
import { useBranchNames } from '@/hooks/useBranchNames'
import { formatDate } from '@/lib/format'
import { StockInForm } from './components/StockInForm'

export function StockInPage() {
  const [recent, setRecent] = useState<Batch[]>([])
  const branchNames = useBranchNames()

  const columns: Column<Batch>[] = [
    { key: 'product', header: 'Product', cell: (b) => b.product_name },
    { key: 'qty', header: 'Received', align: 'right', cell: (b) => b.initial_quantity },
    { key: 'expiry', header: 'Expiry date', cell: (b) => formatDate(b.expiry_date) },
    ...(branchNames.size > 0 ? [{ key: 'branch', header: 'Branch', cell: (b: Batch) => branchNames.get(b.branch_id) ?? '—' }] : []),
  ]

  return (
    <div className="stack">
      <PageHeader title="Receive stock" />
      {recent[0] && (
        <Alert tone="success">
          Received {recent[0].initial_quantity} × {recent[0].product_name}.
        </Alert>
      )}
      <StockInForm onReceived={(batch) => setRecent((previous) => [batch, ...previous])} />
      {recent.length > 0 && (
        <div className="stack">
          <h2>Received in this session</h2>
          <Card flush>
            <Table columns={columns} rows={recent} rowKey={(b) => b.id} />
          </Card>
        </div>
      )}
    </div>
  )
}
