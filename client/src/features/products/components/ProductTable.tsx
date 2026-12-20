import type { Product } from '@/api/types'
import { Money } from '@/components/common/Money'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Table, type Column } from '@/components/ui/Table'
import { toCents } from '@/lib/money'

export function ProductTable({ products, onEdit }: { products: Product[]; onEdit: (product: Product) => void }) {
  const columns: Column<Product>[] = [
    {
      key: 'name',
      header: 'Product',
      cell: (p) => (
        <>
          {p.name} {!p.is_active && <Badge>Inactive</Badge>}
        </>
      ),
    },
    { key: 'barcode', header: 'Barcode', cell: (p) => p.barcode ?? '—' },
    { key: 'category', header: 'Category', cell: (p) => p.category_name ?? '—' },
    { key: 'expiry', header: 'Expiry', cell: (p) => (p.track_expiry ? 'Tracked' : '—') },
    {
      key: 'price',
      header: 'Price',
      align: 'right',
      cell: (p) => (toCents(p.price) > 0 ? <Money value={p.price} /> : <Badge tone="orange">Not set</Badge>),
    },
    {
      key: 'actions',
      header: '',
      align: 'right',
      cell: (p) => (
        <Button variant="secondary" className="btn-small" onClick={() => onEdit(p)}>
          Edit
        </Button>
      ),
    },
  ]
  return <Table columns={columns} rows={products} rowKey={(p) => p.id} empty="No products found." />
}
