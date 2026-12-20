import { Banknote, Smartphone } from 'lucide-react'
import { Money } from '@/components/common/Money'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { Expand } from '@/components/ui/Expand'
import { Input } from '@/components/ui/Input'
import { useToast } from '@/components/ui/toast-context'
import { useOnlineStatus } from '@/hooks/useOnlineStatus'
import { errorMessage } from '@/lib/errors'
import { fromCents, parseAmount } from '@/lib/money'
import type { PayMode, useCheckout } from '../hooks/useCheckout'
import type { CartLine } from '../hooks/useCart'

const MODES: { value: PayMode; label: string }[] = [
  { value: 'cash', label: 'Cash' },
  { value: 'mpesa', label: 'M-Pesa' },
  { value: 'split', label: 'Split' },
]

interface PaymentPanelProps {
  checkout: ReturnType<typeof useCheckout>
  lines: CartLine[]
  totalCents: number
  onPaid: () => void
}

export function PaymentPanel({ checkout, lines, totalCents, onPaid }: PaymentPanelProps) {
  const online = useOnlineStatus()
  const toast = useToast()
  const { mode } = checkout

  async function handlePay() {
    try {
      const sale = await checkout.submit(lines)
      toast.success(`Sale #${sale.id} recorded`)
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
              {m.value === 'cash' && <Banknote className="icon" />}
              {m.value === 'mpesa' && <Smartphone className="icon" />}
              {m.label}
            </Button>
          ))}
        </div>

        <Expand open={mode === 'cash'}>
          <div className="stack">
            <Input
              label="Cash received (optional)"
              inputMode="decimal"
              value={checkout.received}
              onChange={(e) => checkout.setReceived(e.target.value)}
              validate={(v) => (parseAmount(v) === null ? 'Enter an amount like 500 or 500.50' : null)}
            />
            {checkout.changeCents !== null && (
              <div className="kv">
                <span>Change to give</span>
                <strong>
                  <Money value={fromCents(checkout.changeCents)} />
                </strong>
              </div>
            )}
          </div>
        </Expand>

        <Expand open={mode === 'split'}>
          <div className="stack">
            <Input
              label="Paid in cash"
              inputMode="decimal"
              value={checkout.cashPart}
              onChange={(e) => checkout.setCashPart(e.target.value)}
              validate={(v) => {
                const cents = parseAmount(v)
                if (cents === null) return 'Enter an amount like 500 or 500.50'
                if (cents <= 0 || cents >= totalCents) return 'Must be more than 0 and less than the total'
                return null
              }}
            />
            <div className="kv">
              <span>Left for M-Pesa</span>
              <strong>
                <Money value={fromCents(Math.max(checkout.mpesaCents, 0))} />
              </strong>
            </div>
          </div>
        </Expand>

        <Expand open={mode !== 'cash'}>
          <Input
            label="M-Pesa transaction code"
            value={checkout.code}
            maxLength={12}
            autoCapitalize="characters"
            onChange={(e) => checkout.setCode(e.target.value.toUpperCase())}
            validate={(v) => (/^[A-Za-z0-9]{8,12}$/.test(v.trim()) ? null : 'The code is 8 to 12 letters and numbers, like QGH7K2L9XP')}
          />
        </Expand>

        <Expand open={!online}>
          <Alert tone="info">You're offline. Reconnect to take payment.</Alert>
        </Expand>
        {checkout.error && <Alert>{errorMessage(checkout.error)}</Alert>}

        {/* Big, full width and right under the cart: the most-used target on the screen. */}
        <Button className="btn-block btn-lg" loading={checkout.isPending} disabled={!!checkout.problem || !online} onClick={handlePay}>
          Charge <Money value={fromCents(totalCents)} />
        </Button>
      </div>
    </Card>
  )
}
