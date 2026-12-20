import { useMutation, useQueryClient } from '@tanstack/react-query'
import { productsApi } from '@/api/products.api'

export function useCreateCategory() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: productsApi.createCategory,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['categories'] }),
  })
}
