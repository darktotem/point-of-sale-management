import { useState, type FormEvent } from 'react'
import type { Product } from '@/api/types'
import { fieldErrors } from '@/api/client'
import { CategoryPicker } from '@/components/common/CategoryPicker'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Checkbox } from '@/components/ui/Checkbox'
import { FormSection } from '@/components/ui/FormSection'
import { Input } from '@/components/ui/Input'
import { errorMessage } from '@/lib/errors'
import { fromCents, parseAmount, toCents } from '@/lib/money'
import { ROLE } from '@/lib/roles'
import { useAuth } from '@/features/auth/useAuth'
import { useSaveProduct } from '../hooks/useProducts'
import { useToast } from '@/components/ui/toast-context'

interface ProductFormProps {
  product: Product | null // null = new product
  onDone: () => void
}

function shownPrice(value: string | null | undefined) {
  return value && toCents(value) > 0 ? fromCents(toCents(value)) : ''
}

export function ProductForm({ product, onDone }: ProductFormProps) {
  const { user } = useAuth()
  const isGM = user?.role === ROLE.GM
  const save = useSaveProduct()
  const toast = useToast()

  const [name, setName] = useState(product?.name ?? '')
  const [barcode, setBarcode] = useState(product?.barcode ?? '')
  const [categoryId, setCategoryId] = useState<number | null>(product?.category_id ?? null)
  const [trackExpiry, setTrackExpiry] = useState(product?.track_expiry ?? true)
  const [isActive, setIsActive] = useState(product?.is_active ?? true)
  const [price, setPrice] = useState(shownPrice(product?.price))
  const [costPrice, setCostPrice] = useState(shownPrice(product?.cost_price))
  const [priceError, setPriceError] = useState('')

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setPriceError('')

    const input: Parameters<typeof save.mutate>[0]['input'] = {
      name: name.trim(),
      barcode: barcode.trim() || null,
      category_id: categoryId,
      track_expiry: trackExpiry,
    }

    if (isGM) {
      for (const [key, raw] of [['price', price], ['cost_price', costPrice]] as const) {
        if (raw.trim() === '') continue
        const cents = parseAmount(raw)
        if (cents === null) return setPriceError('Enter an amount like 60 or 60.50')
        input[key] = fromCents(cents)
      }
      if (product) input.is_active = isActive
    }

    save.mutate(
      { id: product?.id, input },
      {
        onSuccess: () => {
          toast.success(product ? 'Product updated' : 'Product added')
          onDone()
        },
      },
    )
  }

  const errors = fieldErrors(save.error)

  return (
    <form className="form" onSubmit={handleSubmit}>
      <FormSection title="Product">
      <Input label="Product name" value={name} onChange={(e) => setName(e.target.value)} required maxLength={200} error={errors.name} autoFocus />
      <div className="form-row">
        <Input label="Barcode (optional)" value={barcode} onChange={(e) => setBarcode(e.target.value)} maxLength={64} error={errors.barcode} />
        <CategoryPicker value={categoryId} onChange={setCategoryId} error={errors.category_id} />
      </div>
      </FormSection>
      <FormSection title="Pricing">
      {isGM ? (
        <div className="form-row">
          <Input
            label="Selling price (KSh)"
            inputMode="decimal"
            value={price}
            onChange={(e) => setPrice(e.target.value)}
            error={priceError}
            placeholder="Set before it can be sold"
            validate={(v) => (parseAmount(v) === null ? 'Enter an amount like 60 or 60.50' : null)}
          />
          <Input
            label="Buying price (KSh, optional)"
            inputMode="decimal"
            value={costPrice}
            onChange={(e) => setCostPrice(e.target.value)}
            validate={(v) => (parseAmount(v) === null ? 'Enter an amount like 40 or 40.50' : null)}
          />
        </div>
      ) : (
        <p className="text-sm muted">Only the general manager sets prices. A product can't be sold until it has one.</p>
      )}
      </FormSection>
      <FormSection title="Options">
      <Checkbox label="Has an expiry date (bread, milk, …)" checked={trackExpiry} onChange={(e) => setTrackExpiry(e.target.checked)} />
      {isGM && product && <Checkbox label="Active (untick to stop selling it)" checked={isActive} onChange={(e) => setIsActive(e.target.checked)} />}
      </FormSection>
      {save.error && <Alert>{errorMessage(save.error)}</Alert>}
      <div className="actions">
        <Button variant="secondary" onClick={onDone}>
          Cancel
        </Button>
        <Button type="submit" loading={save.isPending} disabled={!name.trim()}>
          {product ? 'Save changes' : 'Add product'}
        </Button>
      </div>
    </form>
  )
}
