import { request } from './client'
import type { Money, Page, PageParams, PaymentMethod, Role, Sale, SaleStatus, VoidRequest, VoidStatus } from './types'

export interface PaymentInput {
  method: PaymentMethod
  amount: Money
  mpesa_code?: string // required for M-Pesa
  mpesa_phone?: string
}

export interface CreateSaleInput {
  client_sale_id: string // crypto.randomUUID(): makes retries safe
  branch_id?: number // general manager only
  sold_at?: string // offline sales: ISO time it really happened
  items: { product_id: number; quantity: number }[] // no prices: the server decides
  payments: PaymentInput[] // must add up to the server's total
}

export const salesApi = {
  create: (input: CreateSaleInput) => request<Sale>('/sales', { method: 'POST', body: input }),
  list: (
    params: PageParams & {
      branch_id?: number
      cashier_id?: number
      status?: SaleStatus
      date_from?: string
      date_to?: string
    } = {},
  ) => request<Page<Sale>>('/sales', { query: params }),
  get: (id: number) => request<Sale>(`/sales/${id}`),

  requestVoid: (saleId: number, reason: string) =>
    request<VoidRequest>(`/sales/${saleId}/void-requests`, { method: 'POST', body: { reason } }),
  listVoids: (params: PageParams & { status?: VoidStatus; branch_id?: number } = {}) =>
    request<Page<VoidRequest>>('/void-requests', { query: params }),

  /** Who can approve a void by code at this till (for the dropdown). */
  approvers: () => request<{ id: number; name: string; role: Role }[]>('/approvers'),

  /** Supervisor / general manager from their own logged-in account. */
  approveVoid: (id: number) => request<VoidRequest>(`/void-requests/${id}/approve`, { method: 'POST' }),
  /** Cashier submits the 6-digit code the supervisor reads from their phone. */
  approveVoidWithCode: (id: number, supervisorId: number, code: string) =>
    request<VoidRequest>(`/void-requests/${id}/approve-totp`, {
      method: 'POST',
      body: { supervisor_id: supervisorId, code },
    }),
  rejectVoid: (id: number) => request<VoidRequest>(`/void-requests/${id}/reject`, { method: 'POST' }),
}
