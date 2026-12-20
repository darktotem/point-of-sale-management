// Shapes returned by the Flask API. Keep in sync with server/schemas/*.
// Money values are STRINGS ("60.00"): never do float math on them.

export type Role = 'general_manager' | 'supervisor' | 'store_manager' | 'cashier'
export type Money = string
export type ExpiryTier = 'green' | 'yellow' | 'orange' | 'red' | 'none'
export type SaleStatus = 'completed' | 'void_pending' | 'voided'
export type VoidStatus = 'pending' | 'approved' | 'rejected'
export type PaymentMethod = 'cash' | 'mpesa'

export interface Page<T> {
  items: T[]
  page: number
  per_page: number
  total: number
  pages: number
}

// `type` (not interface) so it can be passed as a query-string object
export type PageParams = {
  page?: number
  per_page?: number
}

export interface User {
  id: number
  organization_id: number
  name: string
  email: string
  phone: string | null
  role: Role
  branch_id: number | null // null = general manager (all branches)
  branch_name?: string
  is_active: boolean
  has_totp: boolean
}

export interface LoginResponse {
  token: string
  user: User
}

export interface Branch {
  id: number
  name: string
  location: string | null
  is_active: boolean
  created_at: string
}

export interface Category {
  id: number
  name: string
  parent_id: number | null
}

export interface Product {
  id: number
  name: string
  barcode: string | null
  category_id: number | null
  category_name?: string
  price: Money
  cost_price: Money | null
  track_expiry: boolean
  is_active: boolean
}

export interface Batch {
  id: number
  branch_id: number
  product_id: number
  product_name: string
  barcode: string | null
  quantity: number
  initial_quantity: number
  unit_cost: Money | null
  expiry_date: string | null
  days_to_expiry: number | null
  tier: ExpiryTier
  created_at: string
}

export interface StockLevel {
  product_id: number
  product_name: string
  barcode: string | null
  branch_id?: number // absent when unified
  quantity: number
}

export interface Movement {
  id: number
  branch_id: number
  product_id: number
  product_name: string
  batch_id: number | null
  movement_type: string
  quantity_change: number
  reason: string | null
  user_id: number
  user_name: string
  sale_id: number | null
  created_at: string
}

export interface SaleItem {
  id: number
  product_id: number
  product_name: string
  unit_price: Money
  quantity: number
  line_total: Money
}

export interface Payment {
  id: number
  method: PaymentMethod
  amount: Money
  status: 'pending' | 'confirmed' | 'failed'
  mpesa_code: string | null
}

export interface Sale {
  id: number
  client_sale_id: string
  branch_id: number
  cashier_id: number
  cashier_name: string
  total: Money
  status: SaleStatus
  sold_at: string
  items: SaleItem[]
  payments: Payment[]
}

export interface VoidRequest {
  id: number
  sale_id: number
  sale_total: Money
  requested_by_id: number
  requested_by_name: string
  approved_by_id: number | null
  approved_by_name?: string
  reason: string
  status: VoidStatus
  approval_method: 'totp' | 'remote' | null
  created_at: string
  resolved_at: string | null
}

export interface TierCount {
  batches: number
  units: number
}

export interface SummaryReport {
  period: { from: string; to: string }
  branch_id: number | null // null = all branches combined
  sales: Record<SaleStatus, { count: number; total: Money }>
  net_sales: Money
  payments: Partial<Record<PaymentMethod, Money>>
  stock_movements: Record<string, number>
  stock_on_hand: { units: number; value_at_cost: Money }
  expiry: Record<ExpiryTier, TierCount>
  pending_void_requests: number
}

export interface ExpiryAlerts extends Page<Batch> {
  counts: Record<'yellow' | 'orange' | 'red', TierCount>
}

export interface BranchComparison {
  period: { from: string; to: string }
  branches: { branch_id: number; branch_name: string; sales_count: number; net_sales: Money }[]
  unified: { sales_count: number; net_sales: Money }
}
