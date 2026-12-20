import { Money } from '@/components/common/Money'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { Input } from '@/components/ui/Input'
import { useOnlineStatus } from '@/hooks/useOnlineStatus'
import { errorMessage } from '@/lib/errors'
import { fromCents } from '@/lib/money'
import type { PayMode, useCheckout } from '../hooks/useCheckout'
import type { CartLine } from '../hooks/useCart'

const MODES: { value: PayMode; label: string }[] = [
  { value: 'cash', label: 'Cash' },
  { value: 'mpesa', label: 'M-Pesa' },
  { value: 'split', label: 'Cash + M-Pesa' },
]

interface PaymentPanelProps {
  checkout: ReturnType<typeof useCheckout>
  lines: CartLine[]
  totalCents: number
  onPaid: () => void
}

export function PaymentPanel({ checkout, lines, totalCents, onPaid }: PaymentPanelProps) {
  const online = useOnlineStatus()
  const { mode } = checkout

  async function handlePay() {
    try {
      await checkout.submit(lines)
      onPaid()
    } catch {
      /* the error is shown below; the cart stays so the cashier can retry */
    }
  }

  return (
    <Card>
      <div className="stack">
        <h2>Payment</h2>
        <div className="segmented" role="group" aria-label="Payment method">
          {MODES.map((m) => (
            <Button key={m.value} variant="secondary" aria-pressed={mode === m.value} onClick={() => checkout.setMode(m.value)}>
              {m.label}
            </Button>
          ))}
        </div>

        {mode === 'cash' && (
          <>
            <Input
              label="Cash received (optional)"
              inputMode="decimal"
              value={checkout.received}
              onChange={(e) => checkout.setReceived(e.target.value)}
            />
            {checkout.changeCents !== null && (
              <div className="kv">
                <span>Change to give</span>
                <strong>
                  <Money value={fromCents(checkout.changeCents)} />
                </strong>
              </div>
            )}
          </>
        )}

        {mode === 'split' && (
          <>
            <Input label="Paid in cash" inputMode="decimal" value={checkout.cashPart} onChange={(e) => checkout.setCashPart(e.target.value)} />
            <div className="kv">
              <span>Left for M-Pesa</span>
              <strong>
                <Money value={fromCents(Math.max(checkout.mpesaCents, 0))} />
              </strong>
            </div>
          </>
        )}

        {mode !== 'cash' && (
          <Input
            label="M-Pesa transaction code"
            value={checkout.code}
            maxLength={12}
            autoCapitalize="characters"
            onChange={(e) => checkout.setCode(e.target.value.toUpperCase())}
          />
        )}

        {!online && <Alert tone="info">You're offline. Reconnect to take payment.</Alert>}
        {checkout.error && <Alert>{errorMessage(checkout.error)}</Alert>}
        {checkout.problem && lines.length > 0 && <p className="text-sm muted">{checkout.problem}</p>}

        <Button className="btn-block" loading={checkout.isPending} disabled={!!checkout.problem || !online} onClick={handlePay}>
          Charge <Money value={fromCents(totalCents)} />
        </Button>
      </div>
    </Card>
  )
}
