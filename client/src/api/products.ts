import { request } from './client'
import type { Category, Money, Page, PageParams, Product } from './types'   

export interface ProductInput {
  name: string
  barcode?: string | null
  category_id?: number | null
  track_expiry?: boolean
  
  // Prices: general manager only. The server refuses them from anyone else.
  price?: Money
  cost_price?: Money | null
}

export const productsApi = {
  listCategories: () => request<Category[]>('/categories'),
  createCategory: (input: { name: string; parent_id?: number | null }) =>
    request<Category>('/categories', { method: 'POST', body: input }),

  listProducts: (params: PageParams & { search?: string; category_id?: number; active_only?: boolean } = {}) =>
    request<Page<Product>>('/products', { query: params }),
  getProduct: (id: number) => request<Product>(`/products/${id}`),
  /** Scan lookup: 404 means "new product". */
  getByBarcode: (code: string) => request<Product>(`/products/barcode/${encodeURIComponent(code)}`),
  createProduct: (input: ProductInput) => request<Product>('/products', { method: 'POST', body: input }),
  updateProduct: (id: number, input: Partial<ProductInput> & { is_active?: boolean }) =>
    request<Product>(`/products/${id}`, { method: 'PATCH', body: input }),
}
