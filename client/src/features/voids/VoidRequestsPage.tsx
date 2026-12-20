import { useState } from 'react'
import type { VoidRequest, VoidStatus } from '@/api/types'
import { Money } from '@/components/common/Money'
import { PageHeader } from '@/components/common/PageHeader'
import { Pagination } from '@/components/common/Pagination'
import { Alert } from '@/components/ui/Alert'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { Select } from '@/components/ui/Select'
import { Spinner } from '@/components/ui/Spinner'
import { Table, type Column } from '@/components/ui/Table'
import { useAuth } from '@/features/auth/useAuth'
import { useBranchScope } from '@/hooks/useBranchScope'
import { errorMessage } from '@/lib/errors'
import { formatDateTime } from '@/lib/format'
import { useResolveVoid, useVoidRequests } from './hooks/useVoids'
import { useToast } from '@/components/ui/toast-context'

const TONE = { pending: 'orange', approved: 'green', rejected: 'neutral' } as const

export function VoidRequestsPage() {
  const { user } = useAuth()
  const scope = useBranchScope()
  const [status, setStatus] = useState<VoidStatus | ''>('pending')
  const [page, setPage] = useState(1)
  const resolve = useResolveVoid()
  const toast = useToast()
  const decide = (id: number, action: 'approve' | 'reject') =>
    resolve.mutate({ id, action }, { onSuccess: () => toast.success(action === 'approve' ? 'Void approved' : 'Void rejected') })
  const { data, isPending, error } = useVoidRequests({ page, per_page: 20, status: status || undefined, branch_id: scope.queryBranchId })

  const columns: Column<VoidRequest>[] = [
    { key: 'sale', header: 'Receipt', cell: (v) => `#${v.sale_id}` },
    { key: 'by', header: 'Requested by', cell: (v) => v.requested_by_name },
    { key: 'when', header: 'When', cell: (v) => formatDateTime(v.created_at) },
    { key: 'reason', header: 'Reason', cell: (v) => v.reason },
    { key: 'status', header: 'Status', cell: (v) => <Badge tone={TONE[v.status]}>{v.status}</Badge> },
    { key: 'total', header: 'Amount', align: 'right', cell: (v) => <Money value={v.sale_total} /> },
    {
      key: 'actions',
      header: '',
      align: 'right',
      cell: (v) =>
        v.status !== 'pending' ? null : v.requested_by_id === user?.id ? (
          <span className="muted text-sm">Your request</span>
        ) : (
          <div className="actions">
            <Button variant="secondary" className="btn-small" disabled={resolve.isPending} onClick={() => decide(v.id, 'reject')}>
              Reject
            </Button>
            <Button className="btn-small" disabled={resolve.isPending} onClick={() => decide(v.id, 'approve')}>
              Approve
            </Button>
          </div>
        ),
    },
  ]

  return (
    <div className="stack">
      <PageHeader title="Voids" />
      <Card>
        <div className="toolbar">
          <Select label="Status" value={status} onChange={(e) => { setStatus(e.target.value as VoidStatus | ''); setPage(1) }}>
            <option value="pending">Pending</option>
            <option value="approved">Approved</option>
            <option value="rejected">Rejected</option>
            <option value="">All</option>
          </Select>
        </div>
      </Card>
      {error && <Alert>{errorMessage(error)}</Alert>}
      {resolve.error && <Alert>{errorMessage(resolve.error)}</Alert>}
      {isPending ? (
        <Spinner />
      ) : (
        data && (
          <Card flush>
            <Table columns={columns} rows={data.items} rowKey={(v) => v.id} empty="No void requests." />
            <Pagination page={data.page} pages={data.pages} onChange={setPage} />
          </Card>
        )
      )}
    </div>
  )
}
