import { useQuery } from '@tanstack/react-query'
import { productsApi } from '@/api/products.api'
import { Select } from '@/components/ui/Select'
import { categoryOptions } from '@/lib/categories'

interface CategoryPickerProps {
  value: number | null
  onChange: (id: number | null) => void
  label?: string
  noneLabel?: string
  error?: string
}

export function CategoryPicker({ value, onChange, label = 'Category', noneLabel = 'No category', error }: CategoryPickerProps) {
  const { data: categories = [] } = useQuery({ queryKey: ['categories'], queryFn: productsApi.listCategories })

  return (
    <Select
      label={label}
      value={value ?? ''}
      error={error}
      onChange={(event) => onChange(event.target.value === '' ? null : Number(event.target.value))}
    >
      <option value="">{noneLabel}</option>
      {categoryOptions(categories).map((option) => (
        <option key={option.id} value={option.id}>
          {option.label}
        </option>
      ))}
    </Select>
  )
}
