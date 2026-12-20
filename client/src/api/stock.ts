import { request } from './client'
import type { Batch, ExpiryTier, Money, Movement, Page, PageParams, StockLevel } from './types'

export interface ReceiveStockInput {
  product_id?: number
  barcode?: string // either product_id or barcode
  branch_id?: number // general manager only
  quantity: number
  expiry_date?: string | null // YYYY-MM-DD, required for products that track expiry
  unit_cost?: Money | null
}

export interface WriteOffInput {
  batch_id: number
  quantity: number
  kind: 'expired' | 'damaged'
  reason?: string
}

export interface UpdateBatchExpiryInput {
  expiry_date: string
}

export const stockApi = {
  receive: (input: ReceiveStockInput) => request<Batch>('/stock/receive', { method: 'POST', body: input }),
  writeOff: (input: WriteOffInput) => request<Batch>('/stock/write-off', { method: 'POST', body: input }),
  updateBatchExpiry: (batchId: number, input: UpdateBatchExpiryInput) =>
    request<Batch>(`/stock/batches/${batchId}/expiry-date`, { method: 'PATCH', body: input }),

  levels: (params: PageParams & { branch_id?: number; unified?: boolean } = {}) =>
    request<Page<StockLevel>>('/stock', { query: params }),
  batches: (
    params: PageParams & { branch_id?: number; product_id?: number; tier?: ExpiryTier; include_empty?: boolean } = {},
  ) => request<Page<Batch>>('/stock/batches', { query: params }),
  movements: (params: PageParams & { branch_id?: number; product_id?: number; movement_type?: string } = {}) =>
    request<Page<Movement>>('/stock/movements', { query: params }),
}
