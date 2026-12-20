import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { salesApi } from '@/api/sales.api'

type ListParams = Parameters<typeof salesApi.listVoids>[0]

export function useVoidRequests(params: ListParams) {
  return useQuery({ queryKey: ['voids', 'list', params], queryFn: () => salesApi.listVoids(params), placeholderData: keepPreviousData })
}

export function useResolveVoid() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, action }: { id: number; action: 'approve' | 'reject' }) => (action === 'approve' ? salesApi.approveVoid(id) : salesApi.rejectVoid(id)),
    onSuccess: () => Promise.all(['sales', 'voids', 'stock', 'reports'].map((key) => queryClient.invalidateQueries({ queryKey: [key] }))),
  })
}
