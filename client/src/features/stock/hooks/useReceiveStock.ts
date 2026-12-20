import { useMutation, useQueryClient } from '@tanstack/react-query'
import { stockApi } from '@/api/stock.api'

export function useReceiveStock() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: stockApi.receive,
    onSuccess: async () => {
      await Promise.all([queryClient.invalidateQueries({ queryKey: ['stock'] }), queryClient.invalidateQueries({ queryKey: ['reports'] })])
    },
  })
}
