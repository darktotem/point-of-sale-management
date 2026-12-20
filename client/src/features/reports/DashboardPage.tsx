import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Money } from '@/components/common/Money'
import { SortableGrid } from '@/components/common/SortableGrid'
import { Odometer } from '@/components/ui/Odometer'
import { Flash } from '@/components/ui/Flash'
import { PageHeader } from '@/components/common/PageHeader'
import { Alert } from '@/components/ui/Alert'
import { Card } from '@/components/ui/Card'
import { Input } from '@/components/ui/Input'
import { Spinner } from '@/components/ui/Spinner'
import { Table } from '@/components/ui/Table'
import { useAuth } from '@/features/auth/useAuth'
import { useBranchScope } from '@/hooks/useBranchScope'
import { MOVEMENT_LABELS, TIER_LABELS } from '@/lib/constants'
import { errorMessage } from '@/lib/errors'
import { formatMoney, todayISO } from '@/lib/format'
import { ROLE } from '@/lib/roles'
import { PATHS } from '@/routes/paths'
import { useBranchComparison, useSummary } from './hooks/useReports'

function Stat({ label, children, note }: { label: string; children: React.ReactNode; note?: React.ReactNode }) {
  return (
    <div className="stat">
      <div className="stat-label">{label}</div>
      <div className="stat-value">{children}</div>
      {note && <div className="text-sm muted">{note}</div>}
    </div>
  )
}

export function DashboardPage() {
  const { user } = useAuth()
  const scope = useBranchScope()
  const [from, setFrom] = useState(todayISO())
  const [to, setTo] = useState(todayISO())
  const isGM = user?.role === ROLE.GM

  const period = { date_from: from, date_to: to }
  const summary = useSummary({ ...period, branch_id: scope.queryBranchId })
  const comparison = useBranchComparison(period, isGM)

  const s = summary.data
  const movementRows = s ? Object.entries(s.stock_movements).map(([type, units]) => ({ type, units })) : []

  return (
    <div className="stack">
      <PageHeader title="Dashboard" />
      <Card>
        <div className="toolbar">
          <Input label="From" type="date" value={from} max={to} onChange={(e) => setFrom(e.target.value)} />
          <Input label="To" type="date" value={to} min={from} onChange={(e) => setTo(e.target.value)} />
        </div>
      </Card>

      {summary.error && <Alert>{errorMessage(summary.error)}</Alert>}
      {summary.isPending && <Spinner />}

      {s && (
        <>
          <SortableGrid
            storageKey="pos.dashboard.cards"
            items={[
              { id: 'net', label: 'Net sales', node: <Stat label="Net sales" note={`${s.sales.completed.count + s.sales.void_pending.count} sales`}><Odometer value={formatMoney(s.net_sales)} /></Stat> },
              { id: 'cash', label: 'Cash', node: <Stat label="Cash"><Odometer value={formatMoney(s.payments.cash ?? '0')} /></Stat> },
              { id: 'mpesa', label: 'M-Pesa', node: <Stat label="M-Pesa"><Odometer value={formatMoney(s.payments.mpesa ?? '0')} /></Stat> },
              { id: 'voided', label: 'Voided', node: <Stat label="Voided" note={`${s.sales.voided.count} ${s.sales.voided.count === 1 ? 'sale' : 'sales'}`}><Odometer value={formatMoney(s.sales.voided.total)} /></Stat> },
              { id: 'stock', label: 'Stock on hand', node: <Stat label="Stock on hand" note={`Worth ${formatMoney(s.stock_on_hand.value_at_cost)} at cost`}><Odometer value={`${s.stock_on_hand.units} units`} /></Stat> },
              {
                id: 'pending',
                label: 'Pending voids',
                node: (
                  <Stat label="Pending voids">
                    {s.pending_void_requests > 0 ? <Link to={PATHS.voids}><Odometer value={String(s.pending_void_requests)} /></Link> : 0}
                  </Stat>
                ),
              },
            ]}
          />

          <h2>Expiry</h2>
          <div className="stats">
            {(['yellow', 'orange', 'red'] as const).map((tier) => (
              <Link key={tier} to={PATHS.expiry} className={`stat stat-${tier}`}>
                <div className="stat-label">{TIER_LABELS[tier]}</div>
                <div className="stat-value"><Odometer value={`${s.expiry[tier].units} units`} /></div>
                <div className="text-sm muted">{s.expiry[tier].batches} {s.expiry[tier].batches === 1 ? 'batch' : 'batches'}</div>
              </Link>
            ))}
          </div>

          <h2>Stock movement</h2>
          <Card flush>
            <Table
              columns={[
                { key: 'type', header: 'Type', cell: (r) => MOVEMENT_LABELS[r.type] ?? r.type },
                { key: 'units', header: 'Units', align: 'right', cell: (r) => <Flash value={r.units}>{r.units}</Flash> },
              ]}
              rows={movementRows}
              rowKey={(r) => r.type}
              empty="No stock movement in this period."
            />
          </Card>
        </>
      )}

      {isGM && scope.branchId === null && comparison.data && (
        <>
          <h2>Branches</h2>
          <Card flush>
            <Table
              columns={[
                { key: 'name', header: 'Branch', cell: (b) => b.branch_name },
                { key: 'count', header: 'Sales', align: 'right', cell: (b) => b.sales_count },
                { key: 'net', header: 'Net sales', align: 'right', cell: (b) => <Money value={b.net_sales} /> },
              ]}
              rows={comparison.data.branches}
              rowKey={(b) => b.branch_id}
            />
            <div className="total-row card-pad">
              <span>All branches</span>
              <span>
                {comparison.data.unified.sales_count} sales · <Money value={comparison.data.unified.net_sales} />
              </span>
            </div>
          </Card>
        </>
      )}
    </div>
  )
}
