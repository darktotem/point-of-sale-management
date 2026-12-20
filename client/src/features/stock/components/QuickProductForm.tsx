import { useState, type FormEvent } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { productsApi } from '@/api/products.api'
import type { Product } from '@/api/types'
import { CategoryPicker } from '@/components/common/CategoryPicker'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Checkbox } from '@/components/ui/Checkbox'
import { Input } from '@/components/ui/Input'
import { errorMessage } from '@/lib/errors'
import { useToast } from '@/components/ui/toast-context'

interface QuickProductFormProps {
  initialName: string
  initialBarcode: string
  onCreated: (product: Product) => void
  onCancel: () => void
}

/** New product while receiving stock. No price here: the general manager sets it later. */
export function QuickProductForm({ initialName, initialBarcode, onCreated, onCancel }: QuickProductFormProps) {
  const queryClient = useQueryClient()
  const toast = useToast()
  const [name, setName] = useState(initialName)
  const [barcode, setBarcode] = useState(initialBarcode)
  const [categoryId, setCategoryId] = useState<number | null>(null)
  const [trackExpiry, setTrackExpiry] = useState(true)

  const mutation = useMutation({
    mutationFn: productsApi.createProduct,
    onSuccess: async (product) => {
      await queryClient.invalidateQueries({ queryKey: ['products'] })
      toast.success(`${product.name} created`)
      onCreated(product)
    },
  })

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    mutation.mutate({ name: name.trim(), barcode: barcode.trim() || null, category_id: categoryId, track_expiry: trackExpiry })
  }

  return (
    <form className="form" onSubmit={handleSubmit}>
      <h2>New product</h2>
      <Input label="Product name" value={name} onChange={(e) => setName(e.target.value)} required maxLength={200} autoFocus />
      <div className="form-row">
        <Input label="Barcode" value={barcode} onChange={(e) => setBarcode(e.target.value)} maxLength={64} />
        <CategoryPicker value={categoryId} onChange={setCategoryId} />
      </div>
      <Checkbox label="Has an expiry date" checked={trackExpiry} onChange={(e) => setTrackExpiry(e.target.checked)} />
      {mutation.error && <Alert>{errorMessage(mutation.error)}</Alert>}
      <div className="actions">
        <Button variant="secondary" onClick={onCancel}>
          Cancel
        </Button>
        <Button type="submit" loading={mutation.isPending} disabled={!name.trim()}>
          Create and continue
        </Button>
      </div>
    </form>
  )
}
