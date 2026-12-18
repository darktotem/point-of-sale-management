import { request } from './client'
import type { BranchComparison, ExpiryAlerts, PageParams, SummaryReport } from './types'

type PeriodParams = {
  branch_id?: number // general manager only; omit for all branches combined
  date_from?: string // YYYY-MM-DD, defaults to today
  date_to?: string
}

export const reportsApi = {
  summary: (params: PeriodParams = {}) => request<SummaryReport>('/reports/summary', { query: params }),
  expiryAlerts: (params: PageParams & { branch_id?: number; tier?: 'yellow' | 'orange' | 'red' } = {}) =>
    request<ExpiryAlerts>('/reports/expiry-alerts', { query: params }),
  branches: (params: Omit<PeriodParams, 'branch_id'> = {}) =>
    request<BranchComparison>('/reports/branches', { query: params }),
}
