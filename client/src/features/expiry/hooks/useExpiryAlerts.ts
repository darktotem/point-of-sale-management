import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { reportsApi } from '@/api/reports.api'

export function useExpiryAlerts(params: Parameters<typeof reportsApi.expiryAlerts>[0]) {
  return useQuery({ queryKey: ['reports', 'alerts', params], queryFn: () => reportsApi.expiryAlerts(params), placeholderData: keepPreviousData })
}
