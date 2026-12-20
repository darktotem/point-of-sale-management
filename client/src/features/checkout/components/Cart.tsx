import { Trash2 } from 'lucide-react'
import { Odometer } from '@/components/ui/Odometer'
import { formatMoney } from '@/lib/format'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { fromCents } from '@/lib/money'
import type { useCart } from '../hooks/useCart'
import { CartLine } from './CartLine'

export function Cart({ cart }: { cart: ReturnType<typeof useCart> }) {
  return (
    <Card>
      <div className="stack">
        <div className="page-header">
          <h2>Cart ({cart.itemCount})</h2>
          {cart.lines.length > 0 && (
            <Button variant="ghost" className="btn-small" onClick={cart.clear}>
              <Trash2 className="icon" /> Clear
            </Button>
          )}
        </div>
        {cart.lines.length === 0 ? (
          <p className="muted">Scan or pick an item to start.</p>
        ) : (
          <div>
            {cart.lines.map((line) => (
              <CartLine
                key={line.product.id}
                line={line}
                onQuantity={(quantity) => cart.setQuantity(line.product.id, quantity)}
                onRemove={() => cart.remove(line.product.id)}
              />
            ))}
          </div>
        )}
        <div className="total-row">
          <span>Total</span>
          <Odometer value={formatMoney(fromCents(cart.totalCents))} />
        </div>
      </div>
    </Card>
  )
}
