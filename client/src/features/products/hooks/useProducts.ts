import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { productsApi, type ProductInput } from '@/api/products.api'

type ListParams = Parameters<typeof productsApi.listProducts>[0]

export function useProducts(params: ListParams) {
  return useQuery({
    queryKey: ['products', params],
    queryFn: () => productsApi.listProducts(params),
    placeholderData: keepPreviousData,
  })
}

export function useSaveProduct() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, input }: { id?: number; input: Partial<ProductInput> & { is_active?: boolean } }) =>
      id ? productsApi.updateProduct(id, input) : productsApi.createProduct(input as ProductInput),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['products'] }),
  })
}
