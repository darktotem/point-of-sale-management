import { useState } from 'react'
import type { Batch } from '@/api/types'
import { BatchTable } from '@/components/common/BatchTable'
import { PageHeader } from '@/components/common/PageHeader'
import { Pagination } from '@/components/common/Pagination'
import { WriteOffDialog } from '@/components/common/WriteOffDialog'
import { Alert } from '@/components/ui/Alert'
import { Card } from '@/components/ui/Card'
import { Spinner } from '@/components/ui/Spinner'
import { useAuth } from '@/features/auth/useAuth'
import { useBranchNames } from '@/hooks/useBranchNames'
import { useBranchScope } from '@/hooks/useBranchScope'
import { errorMessage } from '@/lib/errors'
import { ACCESS } from '@/lib/roles'
import { TierSummary } from './components/TierSummary'
import { useExpiryAlerts } from './hooks/useExpiryAlerts'

export function ExpiryAlertsPage() {
  const { user } = useAuth()
  const { canSwitch, branchId, queryBranchId } = useBranchScope()
  const branchNames = useBranchNames()
  const [tier, setTier] = useState<'yellow' | 'orange' | 'red' | null>(null)
  const [page, setPage] = useState(1)
  const [writingOff, setWritingOff] = useState<Batch | null>(null)

  const { data, isPending, error } = useExpiryAlerts({ page, per_page: 25, branch_id: queryBranchId, tier: tier ?? undefined })
  const canWriteOff = !!user && (ACCESS.stockIn as readonly string[]).includes(user.role)

  return (
    <div className="stack">
      <PageHeader title="Expiry alerts" />
      {error && <Alert>{errorMessage(error)}</Alert>}
      {isPending ? (
        <Spinner />
      ) : (
        data && (
          <>
            <TierSummary
              counts={data.counts}
              active={tier}
              onSelect={(next) => {
                setTier(next)
                setPage(1)
              }}
            />
            <Card flush>
              <BatchTable
                batches={data.items}
                branchNames={canSwitch && branchId === null ? branchNames : undefined}
                onWriteOff={canWriteOff ? setWritingOff : undefined}
              />
              <Pagination page={data.page} pages={data.pages} onChange={setPage} />
            </Card>
          </>
        )
      )}
      <WriteOffDialog batch={writingOff} onClose={() => setWritingOff(null)} />
    </div>
  )
}
