import { useRef, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { salesApi, type PaymentInput } from '@/api/sales.api'
import type { Sale } from '@/api/types'
import { fromCents, parseAmount } from '@/lib/money'
import { newId } from '@/lib/uuid'
import type { CartLine } from './useCart'

export type PayMode = 'cash' | 'mpesa' | 'split'

const MPESA_CODE = /^[A-Za-z0-9]{8,12}$/

export function useCheckout(totalCents: number) {
  const queryClient = useQueryClient()
  const [mode, setMode] = useState<PayMode>('cash')
  const [cashPart, setCashPart] = useState('') // split only
  const [code, setCode] = useState('')
  const [received, setReceived] = useState('') // cash only, to work out change
  const [receipt, setReceipt] = useState<Sale | null>(null)

  // The same sale sent again (after a dropped connection) must reuse its id so it can't be recorded twice.
  // A different sale (cart or payment changed) gets a new id.
  const attempt = useRef<{ key: string; id: string } | null>(null)

  const cashCents = mode === 'cash' ? totalCents : mode === 'split' ? (parseAmount(cashPart) ?? 0) : 0
  const mpesaCents = totalCents - cashCents

  let problem: string | null = null
  if (totalCents <= 0) problem = 'Add items to the cart.'
  else if (mode === 'split' && (cashCents <= 0 || cashCents >= totalCents)) problem = 'Enter the cash part: more than 0 and less than the total.'
  else if (mode !== 'cash' && !MPESA_CODE.test(code.trim())) problem = 'Enter the M-Pesa transaction code.'

  const receivedCents = parseAmount(received)
  const changeCents = mode === 'cash' && receivedCents !== null && receivedCents >= totalCents ? receivedCents - totalCents : null

  const mutation = useMutation({
    mutationFn: salesApi.create,
    onSuccess: async () => {
      await Promise.all(['sales', 'stock', 'reports'].map((key) => queryClient.invalidateQueries({ queryKey: [key] })))
    },
  })

  async function submit(lines: CartLine[]): Promise<Sale> {
    const items = lines.map((l) => ({ product_id: l.product.id, quantity: l.quantity }))
    const payments: PaymentInput[] = []
    if (cashCents > 0) payments.push({ method: 'cash', amount: fromCents(cashCents) })
    if (mpesaCents > 0) payments.push({ method: 'mpesa', amount: fromCents(mpesaCents), mpesa_code: code.trim().toUpperCase() })

    const key = JSON.stringify({ items, payments })
    if (attempt.current?.key !== key) attempt.current = { key, id: newId() }

    const sale = await mutation.mutateAsync({ client_sale_id: attempt.current.id, items, payments })
    attempt.current = null
    setReceipt(sale)
    return sale
  }

  /** Close the receipt and get ready for the next customer. */
  function finish() {
    setReceipt(null)
    setMode('cash')
    setCashPart('')
    setCode('')
    setReceived('')
    mutation.reset()
  }

  return {
    mode, setMode, cashPart, setCashPart, code, setCode, received, setReceived,
    cashCents, mpesaCents, changeCents, problem,
    submit, finish, receipt,
    isPending: mutation.isPending,
    error: mutation.error,
  }
}
