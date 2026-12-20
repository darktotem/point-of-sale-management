import { useReducer } from 'react'
import type { Product } from '@/api/types'
import { toCents } from '@/lib/money'

export interface CartLine {
  product: Product
  quantity: number
}

type Action =
  | { type: 'add'; product: Product }
  | { type: 'set'; productId: number; quantity: number }
  | { type: 'remove'; productId: number }
  | { type: 'clear' }

const MAX_QUANTITY = 9999

function reducer(lines: CartLine[], action: Action): CartLine[] {
  switch (action.type) {
    case 'add': {
      const existing = lines.find((l) => l.product.id === action.product.id)
      if (!existing) return [...lines, { product: action.product, quantity: 1 }]
      return lines.map((l) => (l === existing ? { ...l, quantity: Math.min(l.quantity + 1, MAX_QUANTITY) } : l))
    }
    case 'set': {
      const quantity = Math.min(Math.max(1, action.quantity), MAX_QUANTITY)
      return lines.map((l) => (l.product.id === action.productId ? { ...l, quantity } : l))
    }
    case 'remove':
      return lines.filter((l) => l.product.id !== action.productId)
    case 'clear':
      return []
  }
}

export function useCart() {
  const [lines, dispatch] = useReducer(reducer, [])

  // Display only: the server recalculates every price and the total.
  const totalCents = lines.reduce((sum, l) => sum + toCents(l.product.price) * l.quantity, 0)
  const itemCount = lines.reduce((sum, l) => sum + l.quantity, 0)

  return {
    lines,
    totalCents,
    itemCount,
    add: (product: Product) => dispatch({ type: 'add', product }),
    setQuantity: (productId: number, quantity: number) => dispatch({ type: 'set', productId, quantity }),
    remove: (productId: number) => dispatch({ type: 'remove', productId }),
    clear: () => dispatch({ type: 'clear' }),
  }
}
