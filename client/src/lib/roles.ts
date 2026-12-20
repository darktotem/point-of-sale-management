import type { Role } from '@/api/types'

export const ROLE = {
  GM: 'general_manager',
  SUPERVISOR: 'supervisor',
  STOCK: 'stock_manager',
  CASHIER: 'cashier',
} as const satisfies Record<string, Role>

export const ROLE_LABELS: Record<Role, string> = {
  general_manager: 'General manager',
  supervisor: 'Supervisor',
  stock_manager: 'Stock manager',
  cashier: 'Cashier',
}

/** Who may open each screen. The server enforces the real rules; this only hides what you can't use. */
export const ACCESS = {
  checkout: [ROLE.CASHIER, ROLE.SUPERVISOR],
  sales: [ROLE.CASHIER, ROLE.SUPERVISOR, ROLE.GM],
  voids: [ROLE.SUPERVISOR, ROLE.GM],
  products: [ROLE.GM, ROLE.STOCK],
  stock: [ROLE.GM, ROLE.STOCK, ROLE.SUPERVISOR],
  stockIn: [ROLE.GM, ROLE.STOCK],
  expiry: [ROLE.GM, ROLE.STOCK, ROLE.SUPERVISOR],
  reports: [ROLE.SUPERVISOR, ROLE.GM],
  staff: [ROLE.GM],
  branches: [ROLE.GM],
} as const satisfies Record<string, readonly Role[]>
