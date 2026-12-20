import { useState } from 'react'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { ApiError } from '@/api/client'
import { productsApi } from '@/api/products'
import type { Product } from '@/api/types'
import { Money } from '@/components/common/Money'
import { Alert } from '@/components/ui/Alert'
import { Badge } from '@/components/ui/Badge'
import { Card } from '@/components/ui/Card'
import { Input } from '@/components/ui/Input'
import { useBarcodeScanner } from '@/hooks/useBarcodeScanner'
import { useDebounce } from '@/hooks/useDebounce'
import { errorMessage } from '@/lib/errors'
import { toCents } from '@/lib/money'

export function ProductSearch({ onAdd }: { onAdd: (product: Product) => void }) {
  const [search, setSearch] = useState('')
  const [message, setMessage] = useState('')
  const debounced = useDebounce(search.trim())

  const { data } = useQuery({
    queryKey: ['products', { search: debounced, per_page: 12, checkout: true }],
    queryFn: () => productsApi.listProducts({ search: debounced || undefined, per_page: 12 }),
    placeholderData: keepPreviousData,
  })

  function add(product: Product) {
    if (toCents(product.price) <= 0) return
    onAdd(product)
    setSearch('')
    setMessage('')
  }

  async function addByBarcode(code: string) {
    try {
      add(await productsApi.getByBarcode(code))
    } catch (err) {
      setMessage(err instanceof ApiError && err.status === 404 ? `No product with barcode ${code}.` : errorMessage(err))
    }
  }

  useBarcodeScanner((code) => void addByBarcode(code))

  async function handleEnter() {
    const text = search.trim()
    if (!text) return
    if (data && data.items.length === 1 && debounced === text) return add(data.items[0])
    await addByBarcode(text)
  }

  return (
    <Card>
      <div className="stack">
        <Input
          label="Scan a barcode or search by name"
          value={search}
          autoFocus
          onChange={(e) => {
            setSearch(e.target.value)
            setMessage('')
          }}
          onKeyDown={(e) => {
            if (e.key === 'Enter') {
              e.preventDefault()
              void handleEnter()
            }
          }}
        />
        {message && <Alert tone="info">{message}</Alert>}
        <ul className="result-list card card-flush">
          {data?.items.map((product) => {
            const priced = toCents(product.price) > 0
            return (
              <li key={product.id}>
                <button type="button" className="result" disabled={!priced} onClick={() => add(product)}>
                  <span>
                    {product.name} <span className="muted text-sm">{product.barcode}</span>
                  </span>
                  {priced ? <Money value={product.price} /> : <Badge tone="orange">No price</Badge>}
                </button>
              </li>
            )
          })}
          {data && data.items.length === 0 && <li className="table-empty">No products match.</li>}
        </ul>
      </div>
    </Card>
  )
}
