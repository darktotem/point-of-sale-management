export type Role = 'general_manager' | 'store_manager' | 'cashier' | 'supervisor'

export interface User {
  id: number
  organization_id: number
  name: string
  email: string
  phone?: string | null
  role: Role
  branch_id?: number | null
  branch_name?: string | null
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
  location?: string | null
  is_active: boolean
  created_at?: string
}

export interface PageParams {
  page?: number
  per_page?: number
}

export interface Page<T> {
  items: T[]
  page: number
  per_page: number
  total: number
  pages: number
}

export type Money = number | string

export interface Category {
  id: number
  name: string
  parent_id?: number | null
  is_active: boolean
}

export interface Product {
  id: number
  name: string
  barcode?: string | null
  category_id?: number | null
  track_expiry: boolean
  price: Money
  cost_price?: Money | null
  is_active: boolean
}

export type PaymentMethod = 'cash' | 'mpesa' | 'card'
export type SaleStatus = 'completed' | 'void_requested' | 'voided'
export type VoidStatus = 'pending' | 'approved' | 'rejected'

export interface Sale {
  id: number
  client_sale_id: string
  status: SaleStatus
  total: Money
  branch_id: number
  created_at: string
}

export interface VoidRequest {
  id: number
  sale_id: number
  reason: string
  status: VoidStatus
  created_at: string
}

export interface SummaryReport {
  sales_total: Money
  sales_count: number
  gross_profit: Money
}

export interface ExpiryAlerts {
  items: unknown[]
  page: number
  per_page: number
  total: number
  pages: number
}

export interface BranchComparison {
  branches: Array<{ branch_id: number; branch_name: string; sales_total: Money }>
}
