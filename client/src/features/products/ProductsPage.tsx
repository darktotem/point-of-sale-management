import { useState } from 'react'
import { Plus } from 'lucide-react'
import type { Product } from '@/api/types'
import { CategoryPicker } from '@/components/common/CategoryPicker'
import { PageHeader } from '@/components/common/PageHeader'
import { Pagination } from '@/components/common/Pagination'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { Checkbox } from '@/components/ui/Checkbox'
import { Input } from '@/components/ui/Input'
import { Modal } from '@/components/ui/Modal'
import { Spinner } from '@/components/ui/Spinner'
import { useAuth } from '@/features/auth/useAuth'
import { useDebounce } from '@/hooks/useDebounce'
import { errorMessage } from '@/lib/errors'
import { ROLE } from '@/lib/roles'
import { CategoryForm } from './components/CategoryForm'
import { ProductForm } from './components/ProductForm'
import { ProductTable } from './components/ProductTable'
import { useProducts } from './hooks/useProducts'

export function ProductsPage() {
  const { user } = useAuth()
  const [search, setSearch] = useState('')
  const [categoryId, setCategoryId] = useState<number | null>(null)
  const [showInactive, setShowInactive] = useState(false)
  const [page, setPage] = useState(1)
  const [editing, setEditing] = useState<Product | 'new' | null>(null)
  const [addingCategory, setAddingCategory] = useState(false)
  const debouncedSearch = useDebounce(search)

  const { data, isPending, error } = useProducts({
    page,
    per_page: 20,
    search: debouncedSearch.trim() || undefined,
    category_id: categoryId ?? undefined,
    active_only: showInactive ? false : undefined,
  })

  return (
    <div className="stack">
      <PageHeader title="Products">
        <div className="actions">
          <Button variant="secondary" onClick={() => setAddingCategory(true)}>
            Add category
          </Button>
          <Button onClick={() => setEditing('new')}>
            <Plus className="icon" /> Add product
          </Button>
        </div>
      </PageHeader>

      <Card>
        <div className="toolbar">
          <div className="toolbar-grow">
            <Input
              label="Search"
              placeholder="Name or barcode"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value)
                setPage(1)
              }}
            />
          </div>
          <CategoryPicker
            label="Category"
            noneLabel="All categories"
            value={categoryId}
            onChange={(id) => {
              setCategoryId(id)
              setPage(1)
            }}
          />
          {user?.role === ROLE.GM && (
            <Checkbox
              label="Show inactive"
              checked={showInactive}
              onChange={(e) => {
                setShowInactive(e.target.checked)
                setPage(1)
              }}
            />
          )}
        </div>
      </Card>

      {error && <Alert>{errorMessage(error)}</Alert>}
      {isPending ? (
        <Spinner />
      ) : (
        data && (
          <Card flush>
            <ProductTable products={data.items} onEdit={setEditing} />
            <Pagination page={data.page} pages={data.pages} onChange={setPage} />
          </Card>
        )
      )}

      <Modal open={editing !== null} onClose={() => setEditing(null)} title={editing === 'new' ? 'Add product' : 'Edit product'}>
        {editing !== null && <ProductForm product={editing === 'new' ? null : editing} onDone={() => setEditing(null)} />}
      </Modal>
      <Modal open={addingCategory} onClose={() => setAddingCategory(false)} title="Add category">
        <CategoryForm onDone={() => setAddingCategory(false)} />
      </Modal>
    </div>
  )
}
