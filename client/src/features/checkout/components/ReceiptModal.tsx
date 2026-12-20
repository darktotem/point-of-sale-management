import { Printer } from 'lucide-react'
import type { Sale } from '@/api/types'
import { Money } from '@/components/common/Money'
import { Button } from '@/components/ui/Button'
import { Modal } from '@/components/ui/Modal'
import { formatDateTime } from '@/lib/format'

interface ReceiptModalProps {
  sale: Sale | null
  onClose: () => void
}

export function ReceiptModal({ sale, onClose }: ReceiptModalProps) {
  return (
    <Modal open={sale !== null} onClose={onClose} title="Sale complete">
      {sale && (
        <div className="receipt reveal-slow">
          <div>
            <strong>Receipt #{sale.id}</strong>
            <div className="text-sm muted">
              {formatDateTime(sale.sold_at)} · {sale.cashier_name}
            </div>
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
            {sale.payments.map((payment) => (
              <div key={payment.id} className="kv text-sm">
                <span>{payment.method === 'cash' ? 'Cash' : `M-Pesa ${payment.mpesa_code ?? ''}`}</span>
                <Money value={payment.amount} />
              </div>
            ))}
          </div>
          <div className="actions no-print">
            <Button variant="secondary" onClick={() => window.print()}>
              <Printer className="icon" /> Print
            </Button>
            <Button className="btn-lg" onClick={onClose}>
              New sale
            </Button>
          </div>
        </div>
      )}
    </Modal>
  )
}
