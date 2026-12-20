import { useState, type FormEvent } from 'react'
import { useQuery } from '@tanstack/react-query'
import { adminApi } from '@/api/admin.api'
import { ApiError, fieldErrors } from '@/api/client'
import { productsApi } from '@/api/products.api'
import type { Batch, Product } from '@/api/types'
import { Money } from '@/components/common/Money'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { Input } from '@/components/ui/Input'
import { Select } from '@/components/ui/Select'
import { useAuth } from '@/features/auth/useAuth'
import { useBarcodeScanner } from '@/hooks/useBarcodeScanner'
import { useBranchScope } from '@/hooks/useBranchScope'
import { useDebounce } from '@/hooks/useDebounce'
import { errorMessage } from '@/lib/errors'
import { fromCents, parseAmount, toCents } from '@/lib/money'
import { todayISO } from '@/lib/format'
import { ROLE } from '@/lib/roles'
import { useProductSearch } from '../hooks/useProductSearch'
import { useReceiveStock } from '../hooks/useReceiveStock'
import { QuickProductForm } from './QuickProductForm'
import { useToast } from '@/components/ui/toast-context'

export function StockInForm({ onReceived }: { onReceived: (batch: Batch) => void }) {
  const { user } = useAuth()
  const { branchId } = useBranchScope()
  const isGM = user?.role === ROLE.GM
  const receive = useReceiveStock()
  const toast = useToast()

  const [query, setQuery] = useState('')
  const [lookupError, setLookupError] = useState('')
  const [selected, setSelected] = useState<Product | null>(null)
  const [creating, setCreating] = useState(false)

  const [quantity, setQuantity] = useState('')
  const [expiry, setExpiry] = useState('')
  const [unitCost, setUnitCost] = useState('')
  const [branchChoice, setBranchChoice] = useState<string>(branchId ? String(branchId) : '')
  const [costError, setCostError] = useState('')

  const debounced = useDebounce(query.trim())
  const { data: matches, isFetching } = useProductSearch(debounced, !selected && !creating)
  const { data: branches } = useQuery({ queryKey: ['branches'], queryFn: adminApi.listBranches, enabled: isGM })

  function pick(product: Product) {
    setSelected(product)
    setLookupError('')
    setQuery('')
    receive.reset()
  }

  async function lookupBarcode(code: string) {
    try {
      pick(await productsApi.getByBarcode(code))
    } catch (err) {
      if (err instanceof ApiError && err.status === 404) {
        setQuery(code)
        setLookupError(`No product has barcode ${code}. Pick one below or add it as new.`)
      } else {
        setLookupError(errorMessage(err))
      }
    }
  }

  useBarcodeScanner((code) => void lookupBarcode(code), !selected && !creating)

  async function handleEnter() {
    const text = query.trim()
    if (!text) return
    if (matches && matches.items.length === 1) return pick(matches.items[0])
    await lookupBarcode(text)
  }

  function reset() {
    setSelected(null)
    setQuantity('')
    setExpiry('')
    setUnitCost('')
    setCostError('')
    receive.reset()
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    if (!selected) return
    setCostError('')

    let cost: string | undefined
    if (unitCost.trim()) {
      const cents = parseAmount(unitCost)
      if (cents === null) return setCostError('Enter an amount like 50 or 50.50')
      cost = fromCents(cents)
    }

    receive.mutate(
      {
        product_id: selected.id,
        quantity: Number(quantity),
        expiry_date: selected.track_expiry ? expiry : null,
        unit_cost: cost,
        branch_id: isGM ? Number(branchChoice) : undefined,
      },
      {
        onSuccess: (batch) => {
          toast.success(`Received ${batch.quantity} × ${batch.product_name}`)
          onReceived(batch)
          reset()
        },
      },
    )
  }

  if (creating) {
    return (
      <Card>
        <QuickProductForm
          initialName={/^\d+$/.test(query.trim()) ? '' : query.trim()}
          initialBarcode={/^\d+$/.test(query.trim()) ? query.trim() : ''}
          onCancel={() => setCreating(false)}
          onCreated={(product) => {
            setCreating(false)
            pick(product)
          }}
        />
      </Card>
    )
  }

  if (!selected) {
    const showNone = debounced.length >= 2 && !isFetching && matches?.items.length === 0
    return (
      <Card>
        <div className="stack">
          <Input
            label="Scan a barcode or type a product name"
            value={query}
            autoFocus
            onChange={(e) => {
              setQuery(e.target.value)
              setLookupError('')
            }}
            onKeyDown={(e) => {
              if (e.key === 'Enter') {
                e.preventDefault()
                void handleEnter()
              }
            }}
          />
          {lookupError && <Alert tone="info">{lookupError}</Alert>}
          {matches && matches.items.length > 0 && (
            <ul className="result-list card card-flush">
              {matches.items.map((product) => (
                <li key={product.id}>
                  <button type="button" className="result" onClick={() => pick(product)}>
                    <span>
                      {product.name} <span className="muted text-sm">{product.barcode}</span>
                    </span>
                    <span className="muted text-sm">{product.category_name}</span>
                  </button>
                </li>
              ))}
            </ul>
          )}
          {(showNone || lookupError) && (
            <div>
              <Button variant="secondary" onClick={() => setCreating(true)}>
                Add “{query.trim() || 'new product'}” as a new product
              </Button>
            </div>
          )}
        </div>
      </Card>
    )
  }

  const errors = fieldErrors(receive.error)
  const priced = toCents(selected.price) > 0

  return (
    <Card>
      <form className="form" onSubmit={handleSubmit}>
        <div className="page-header">
          <div>
            <h2>{selected.name}</h2>
            <p className="text-sm muted">
              {[selected.barcode, selected.category_name].filter(Boolean).join(' · ') || 'No barcode or category'}
            </p>
          </div>
          <div className="actions">
            {priced ? <Money value={selected.price} /> : <span className="muted-inline">No price yet</span>}
            <Button variant="secondary" onClick={reset}>
              Change product
            </Button>
          </div>
        </div>

        <div className="form-row">
          <Input
            label="Quantity received"
            type="number"
            min={1}
            required
            autoFocus
            value={quantity}
            onChange={(e) => setQuantity(e.target.value)}
            validate={(v) => (Number.isInteger(Number(v)) && Number(v) >= 1 ? null : 'Enter a whole number, 1 or more')}
            error={errors.quantity}
          />
          {selected.track_expiry ? (
            <Input
              label="Expiry date"
              type="date"
              required
              min={todayISO()}
              value={expiry}
              onChange={(e) => setExpiry(e.target.value)}
              error={errors.expiry_date}
            />
          ) : (
            <p className="text-sm muted">This product has no expiry date.</p>
          )}
        </div>
        <div className="form-row">
          <Input label="Buying price per unit (optional)" inputMode="decimal" value={unitCost} onChange={(e) => setUnitCost(e.target.value)} error={costError} />
          {isGM && (
            <Select label="Branch" value={branchChoice} onChange={(e) => setBranchChoice(e.target.value)} required>
              <option value="">Choose a branch</option>
              {branches?.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.name}
                </option>
              ))}
            </Select>
          )}
        </div>

        {receive.error && <Alert>{errorMessage(receive.error)}</Alert>}
        <div className="actions">
          <Button type="submit" loading={receive.isPending} disabled={!quantity || (isGM && !branchChoice)}>
            Receive stock
          </Button>
        </div>
      </form>
    </Card>
  )
}
