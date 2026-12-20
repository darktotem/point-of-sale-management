import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { productsApi } from '@/api/products.api'

/** Up to 8 products matching a name or barcode. Waits for 2+ characters. */
export function useProductSearch(text: string, enabled = true) {
  return useQuery({
    queryKey: ['products', { search: text, per_page: 8 }],
    queryFn: () => productsApi.listProducts({ search: text, per_page: 8 }),
    enabled: enabled && text.length >= 2,
    placeholderData: keepPreviousData,
  })
}
