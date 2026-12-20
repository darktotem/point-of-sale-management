import { PageHeader } from '@/components/common/PageHeader'
import { Cart } from './components/Cart'
import { PaymentPanel } from './components/PaymentPanel'
import { ProductSearch } from './components/ProductSearch'
import { ReceiptModal } from './components/ReceiptModal'
import { useCart } from './hooks/useCart'
import { useCheckout } from './hooks/useCheckout'

export function CheckoutPage() {
  const cart = useCart()
  const checkout = useCheckout(cart.totalCents)

  return (
    <div className="stack">
      <PageHeader title="Checkout" />
      <div className="split">
        <ProductSearch onAdd={cart.add} />
        <div className="stack">
          <Cart cart={cart} />
          <PaymentPanel checkout={checkout} lines={cart.lines} totalCents={cart.totalCents} onPaid={cart.clear} />
        </div>
      </div>
      <ReceiptModal sale={checkout.receipt} onClose={checkout.finish} />
    </div>
  )
}
