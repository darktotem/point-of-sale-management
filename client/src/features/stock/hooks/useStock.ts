import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { stockApi } from '@/api/stock.api'

export function useStockLevels(params: Parameters<typeof stockApi.levels>[0]) {
  return useQuery({ queryKey: ['stock', 'levels', params], queryFn: () => stockApi.levels(params), placeholderData: keepPreviousData })
}

export function useBatches(params: Parameters<typeof stockApi.batches>[0]) {
  return useQuery({ queryKey: ['stock', 'batches', params], queryFn: () => stockApi.batches(params), placeholderData: keepPreviousData })
}

export function useMovements(params: Parameters<typeof stockApi.movements>[0]) {
  return useQuery({ queryKey: ['stock', 'movements', params], queryFn: () => stockApi.movements(params), placeholderData: keepPreviousData })
}
