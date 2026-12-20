import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { salesApi } from '@/api/sales.api'

type ListParams = Parameters<typeof salesApi.list>[0]

export function useSales(params: ListParams) {
  return useQuery({ queryKey: ['sales', 'list', params], queryFn: () => salesApi.list(params), placeholderData: keepPreviousData })
}

export function useSale(id: number | null) {
  return useQuery({ queryKey: ['sales', 'one', id], queryFn: () => salesApi.get(id!), enabled: id !== null })
}

/** The open void request for a sale that is waiting for approval. */
export function usePendingVoid(saleId: number | null, enabled: boolean) {
  return useQuery({
    queryKey: ['voids', 'for-sale', saleId],
    queryFn: async () => (await salesApi.listVoids({ status: 'pending', per_page: 100 })).items.find((v) => v.sale_id === saleId) ?? null,
    enabled: enabled && saleId !== null,
  })
}

export function useApprovers(enabled: boolean) {
  return useQuery({ queryKey: ['approvers'], queryFn: salesApi.approvers, enabled })
}

function useInvalidateAll() {
  const queryClient = useQueryClient()
  return () => Promise.all(['sales', 'voids', 'stock', 'reports'].map((key) => queryClient.invalidateQueries({ queryKey: [key] })))
}

export function useRequestVoid() {
  const invalidate = useInvalidateAll()
  return useMutation({ mutationFn: ({ saleId, reason }: { saleId: number; reason: string }) => salesApi.requestVoid(saleId, reason), onSuccess: invalidate })
}

export function useApproveWithCode() {
  const invalidate = useInvalidateAll()
  return useMutation({
    mutationFn: ({ id, supervisorId, code }: { id: number; supervisorId: number; code: string }) => salesApi.approveVoidWithCode(id, supervisorId, code),
    onSuccess: invalidate,
  })
}
