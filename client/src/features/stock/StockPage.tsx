import { useState } from 'react'
import { PageHeader } from '@/components/common/PageHeader'
import { Pagination } from '@/components/common/Pagination'
import { Alert } from '@/components/ui/Alert'
import { Card } from '@/components/ui/Card'
import { Flash } from '@/components/ui/Flash'
import { Checkbox } from '@/components/ui/Checkbox'
import { Spinner } from '@/components/ui/Spinner'
import { Table, type Column } from '@/components/ui/Table'
import type { StockLevel } from '@/api/types'
import { useBranchNames } from '@/hooks/useBranchNames'
import { useBranchScope } from '@/hooks/useBranchScope'
import { errorMessage } from '@/lib/errors'
import { StockTabs } from './components/StockTabs'
import { useStockLevels } from './hooks/useStock'

export function StockPage() {
  const { canSwitch, branchId, queryBranchId } = useBranchScope()
  const branchNames = useBranchNames()
  const [unified, setUnified] = useState(false)
  const [page, setPage] = useState(1)

  const { data, isPending, error } = useStockLevels({ page, per_page: 25, branch_id: queryBranchId, unified: unified || undefined })

  const showBranch = canSwitch && branchId === null && !unified
  const columns: Column<StockLevel>[] = [
    { key: 'product', header: 'Product', cell: (r) => r.product_name },
    { key: 'barcode', header: 'Barcode', cell: (r) => r.barcode ?? '—' },
    ...(showBranch ? [{ key: 'branch', header: 'Branch', cell: (r: StockLevel) => branchNames.get(r.branch_id ?? 0) ?? '—' }] : []),
    { key: 'qty', header: 'Units', align: 'right', cell: (r) => <Flash value={r.quantity}>{r.quantity}</Flash> },
  ]

  return (
    <div className="stack">
      <PageHeader title="Stock">
        {canSwitch && branchId === null && (
          <Checkbox
            label="Combine all branches"
            checked={unified}
            onChange={(e) => {
              setUnified(e.target.checked)
              setPage(1)
            }}
          />
        )}
      </PageHeader>
      <StockTabs />
      {error && <Alert>{errorMessage(error)}</Alert>}
      {isPending ? (
        <Spinner />
      ) : (
        data && (
          <Card flush>
            <Table columns={columns} rows={data.items} rowKey={(r) => `${r.product_id}-${r.branch_id ?? 'all'}`} empty="Nothing in stock yet." />
            <Pagination page={data.page} pages={data.pages} onChange={setPage} />
          </Card>
        )
      )}
    </div>
  )
}
