import { useState } from 'react'
import { Money } from '@/components/common/Money'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Spinner } from '@/components/ui/Spinner'
import { useAuth } from '@/features/auth/useAuth'
import { errorMessage } from '@/lib/errors'
import { formatDateTime } from '@/lib/format'
import { ROLE } from '@/lib/roles'
import { usePendingVoid, useSale } from '../hooks/useSales'
import { ApproveWithCodeForm } from './ApproveWithCodeForm'
import { RequestVoidForm } from './RequestVoidForm'
import { SaleStatusBadge } from './SaleStatusBadge'

type Step = 'view' | 'request' | 'code'

export function SaleDetail({ saleId, onClose }: { saleId: number; onClose: () => void }) {
  const { user } = useAuth()
  const { data: sale, isPending, error } = useSale(saleId)
  const [step, setStep] = useState<Step>('view')
  const pending = usePendingVoid(saleId, sale?.status === 'void_pending')

  if (isPending) return <Spinner />
  if (error || !sale) return <Alert>{errorMessage(error)}</Alert>

  const canRequest = (user?.role === ROLE.CASHIER || user?.role === ROLE.SUPERVISOR) && sale.status === 'completed'
  const voidRequest = pending.data
  const canUseCode = voidRequest && voidRequest.requested_by_id === user?.id

  if (step === 'request') return <RequestVoidForm saleId={sale.id} onDone={() => setStep('view')} />
  if (step === 'code' && voidRequest) return <ApproveWithCodeForm voidRequest={voidRequest} onDone={() => setStep('view')} />

  return (
    <div className="stack">
      <div className="kv">
        <span className="muted">
          Receipt #{sale.id} · {formatDateTime(sale.sold_at)} · {sale.cashier_name}
        </span>
        <SaleStatusBadge status={sale.status} />
      </div>
      <div>
        {sale.items.map((item) => (
          <div key={item.id} className="kv text-sm">
            <span>
              {item.quantity} × {item.product_name}
            </span>
            <Money value={item.line_total} />
          </div>
        ))}
      </div>
      <div className="total-row">
        <span>Total</span>
        <Money value={sale.total} />
      </div>
      <div>
        {sale.payments.map((p) => (
          <div key={p.id} className="kv text-sm">
            <span>{p.method === 'cash' ? 'Cash' : `M-Pesa ${p.mpesa_code ?? ''}`}</span>
            <Money value={p.amount} />
          </div>
        ))}
      </div>

      {sale.status === 'void_pending' && voidRequest && (
        <Alert tone="info">
          Void requested by {voidRequest.requested_by_name}: “{voidRequest.reason}”.{' '}
          {canUseCode ? 'Get a supervisor to approve it with their code.' : 'It is waiting on the Voids page.'}
        </Alert>
      )}

      <div className="actions">
        <Button variant="secondary" onClick={onClose}>
          Close
        </Button>
        {canRequest && <Button onClick={() => setStep('request')}>Request void</Button>}
        {canUseCode && <Button onClick={() => setStep('code')}>Approve with code</Button>}
      </div>
    </div>
  )
}
