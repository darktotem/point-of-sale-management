import { Money } from '@/components/common/Money'
import { Button } from '@/components/ui/Button'
import { fromCents, toCents } from '@/lib/money'
import type { CartLine as Line } from '../hooks/useCart'

interface CartLineProps {
  line: Line
  onQuantity: (quantity: number) => void
  onRemove: () => void
}

export function CartLine({ line, onQuantity, onRemove }: CartLineProps) {
  const { product, quantity } = line
  return (
    <div className="line">
      <div>
        <div>{product.name}</div>
        <div className="text-sm muted">
          <Money value={product.price} /> each
        </div>
      </div>
      <div className="stepper">
        <Button variant="secondary" className="btn-small" aria-label={`Fewer ${product.name}`} disabled={quantity <= 1} onClick={() => onQuantity(quantity - 1)}>
          −
        </Button>
        <input
          type="number"
          min={1}
          aria-label={`Quantity of ${product.name}`}
          value={quantity}
          onChange={(e) => onQuantity(Number(e.target.value) || 1)}
        />
        <Button variant="secondary" className="btn-small" aria-label={`More ${product.name}`} onClick={() => onQuantity(quantity + 1)}>
          +
        </Button>
      </div>
      <div>
        <Button variant="ghost" className="btn-small" onClick={onRemove}>
          Remove
        </Button>
      </div>
      <div className="align-right">
        <Money value={fromCents(toCents(product.price) * quantity)} />
      </div>
    </div>
  )
}
