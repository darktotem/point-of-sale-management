import { useState } from 'react'
import type { Sale, SaleStatus } from '@/api/types'
import { Money } from '@/components/common/Money'
import { PageHeader } from '@/components/common/PageHeader'
import { Pagination } from '@/components/common/Pagination'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { Input } from '@/components/ui/Input'
import { Modal } from '@/components/ui/Modal'
import { Select } from '@/components/ui/Select'
import { Spinner } from '@/components/ui/Spinner'
import { Table, type Column } from '@/components/ui/Table'
import { useBranchScope } from '@/hooks/useBranchScope'
import { errorMessage } from '@/lib/errors'
import { formatDateTime, todayISO } from '@/lib/format'
import { SaleDetail } from './components/SaleDetail'
import { SaleStatusBadge } from './components/SaleStatusBadge'
import { useSales } from './hooks/useSales'

export function SalesPage() {
  const scope = useBranchScope()
  const [from, setFrom] = useState(todayISO())
  const [to, setTo] = useState(todayISO())
  const [status, setStatus] = useState<SaleStatus | ''>('')
  const [page, setPage] = useState(1)
  const [selectedId, setSelectedId] = useState<number | null>(null)

  const { data, isPending, error } = useSales({
    page,
    per_page: 20,
    date_from: from,
    date_to: to,
    status: status || undefined,
    branch_id: scope.queryBranchId,
  })

  const columns: Column<Sale>[] = [
    { key: 'id', header: 'Receipt', cell: (s) => `#${s.id}` },
    { key: 'time', header: 'Time', cell: (s) => formatDateTime(s.sold_at) },
    { key: 'cashier', header: 'Cashier', cell: (s) => s.cashier_name },
    { key: 'status', header: 'Status', cell: (s) => <SaleStatusBadge status={s.status} /> },
    { key: 'total', header: 'Total', align: 'right', cell: (s) => <Money value={s.total} /> },
    {
      key: 'open',
      header: '',
      align: 'right',
      cell: (s) => (
        <Button variant="secondary" className="btn-small" onClick={() => setSelectedId(s.id)}>
          Open
        </Button>
      ),
    },
  ]

  return (
    <div className="stack">
      <PageHeader title="Sales" />
      <Card>
        <div className="toolbar">
          <Input label="From" type="date" value={from} max={to} onChange={(e) => { setFrom(e.target.value); setPage(1) }} />
          <Input label="To" type="date" value={to} min={from} onChange={(e) => { setTo(e.target.value); setPage(1) }} />
          <Select label="Status" value={status} onChange={(e) => { setStatus(e.target.value as SaleStatus | ''); setPage(1) }}>
            <option value="">All</option>
            <option value="completed">Completed</option>
            <option value="void_pending">Void pending</option>
            <option value="voided">Voided</option>
          </Select>
        </div>
      </Card>
      {error && <Alert>{errorMessage(error)}</Alert>}
      {isPending ? (
        <Spinner />
      ) : (
        data && (
          <Card flush>
            <Table columns={columns} rows={data.items} rowKey={(s) => s.id} empty="No sales in this period." />
            <Pagination page={data.page} pages={data.pages} onChange={setPage} />
          </Card>
        )
      )}
      <Modal open={selectedId !== null} onClose={() => setSelectedId(null)} title="Sale">
        {selectedId !== null && <SaleDetail saleId={selectedId} onClose={() => setSelectedId(null)} />}
      </Modal>
    </div>
  )
}
