import { useState } from 'react'
import type { Batch, ExpiryTier } from '@/api/types'
import { BatchTable } from '@/components/common/BatchTable'
import { PageHeader } from '@/components/common/PageHeader'
import { Pagination } from '@/components/common/Pagination'
import { WriteOffDialog } from '@/components/common/WriteOffDialog'
import { Alert } from '@/components/ui/Alert'
import { Card } from '@/components/ui/Card'
import { Select } from '@/components/ui/Select'
import { Spinner } from '@/components/ui/Spinner'
import { useAuth } from '@/features/auth/useAuth'
import { useBranchNames } from '@/hooks/useBranchNames'
import { useBranchScope } from '@/hooks/useBranchScope'
import { TIER_LABELS } from '@/lib/constants'
import { errorMessage } from '@/lib/errors'
import { ACCESS } from '@/lib/roles'
import { StockTabs } from './components/StockTabs'
import { useBatches } from './hooks/useStock'

export function BatchesPage() {
  const { user } = useAuth()
  const { canSwitch, branchId, queryBranchId } = useBranchScope()
  const branchNames = useBranchNames()
  const [tier, setTier] = useState<ExpiryTier | ''>('')
  const [page, setPage] = useState(1)
  const [writingOff, setWritingOff] = useState<Batch | null>(null)

  const { data, isPending, error } = useBatches({ page, per_page: 25, branch_id: queryBranchId, tier: tier || undefined })
  const canWriteOff = !!user && (ACCESS.stockIn as readonly string[]).includes(user.role)

  return (
    <div className="stack">
      <PageHeader title="Stock" />
      <StockTabs />
      <Card>
        <div className="toolbar">
          <Select
            label="Time left"
            value={tier}
            onChange={(e) => {
              setTier(e.target.value as ExpiryTier | '')
              setPage(1)
            }}
          >
            <option value="">All batches</option>
            {(['red', 'orange', 'yellow', 'green', 'none'] as const).map((t) => (
              <option key={t} value={t}>
                {TIER_LABELS[t]}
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
            <BatchTable
              batches={data.items}
              branchNames={canSwitch && branchId === null ? branchNames : undefined}
              onWriteOff={canWriteOff ? setWritingOff : undefined}
            />
            <Pagination page={data.page} pages={data.pages} onChange={setPage} />
          </Card>
        )
      )}
      <WriteOffDialog batch={writingOff} onClose={() => setWritingOff(null)} />
    </div>
  )
}
