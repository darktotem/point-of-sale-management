import { useState } from 'react'
import { Minus, Plus, Trash2 } from 'lucide-react'
import { Money } from '@/components/common/Money'
import { Button } from '@/components/ui/Button'
import { Expand } from '@/components/ui/Expand'
import { Flash } from '@/components/ui/Flash'
import { fromCents, toCents } from '@/lib/money'
import type { CartLine as Line } from '../hooks/useCart'

interface CartLineProps {
  line: Line
  onQuantity: (quantity: number) => void
  onRemove: () => void
}

export function CartLine({ line, onQuantity, onRemove }: CartLineProps) {
  const { product, quantity } = line
  const [leaving, setLeaving] = useState(false)

  // The line folds up first; only then is it really removed, so the rows below slide up into the gap.
  function remove() {
    setLeaving(true)
    window.setTimeout(onRemove, 300)
  }

  return (
    <Expand open={!leaving} appear>
      <div className="line fold">
        <div>
          <div>{product.name}</div>
          <div className="text-sm muted">
            <Money value={product.price} /> each
          </div>
        </div>
        <div className="stepper">
          <Button variant="secondary" className="btn-small" aria-label={`Fewer ${product.name}`} disabled={quantity <= 1} onClick={() => onQuantity(quantity - 1)}>
            <Minus className="icon" />
          </Button>
          <input type="number" min={1} aria-label={`Quantity of ${product.name}`} value={quantity} onChange={(e) => onQuantity(Number(e.target.value) || 1)} />
          <Button variant="secondary" className="btn-small" aria-label={`More ${product.name}`} onClick={() => onQuantity(quantity + 1)}>
            <Plus className="icon" />
          </Button>
        </div>
        <div>
          <Button variant="ghost" className="btn-small btn-icon" aria-label={`Remove ${product.name}`} onClick={remove}>
            <Trash2 className="icon" />
          </Button>
        </div>
        <div className="align-right">
          <Flash value={quantity}>
            <Money value={fromCents(toCents(product.price) * quantity)} />
          </Flash>
        </div>
      </div>
    </Expand>
  )
}
