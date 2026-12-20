import { useQuery } from '@tanstack/react-query'
import { reportsApi } from '@/api/reports.api'

export function useSummary(params: Parameters<typeof reportsApi.summary>[0]) {
  return useQuery({ queryKey: ['reports', 'summary', params], queryFn: () => reportsApi.summary(params) })
}

export function useBranchComparison(params: Parameters<typeof reportsApi.branches>[0], enabled: boolean) {
  return useQuery({ queryKey: ['reports', 'branches', params], queryFn: () => reportsApi.branches(params), enabled })
}
