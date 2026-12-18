import type { Role } from '@/api/types'

export const ROLE_LABELS = {
  general_manager: 'General Manager',
  store_manager: 'Store Manager',
  cashier: 'Cashier',
  supervisor: 'Supervisor',
} as const

export const ROLE = {
  GM: 'general_manager',
  STORE: 'store_manager',
  CASHIER: 'cashier',
  SUPERVISOR: 'supervisor',
} as const satisfies Record<string, Role>

export const ACCESS = {
  checkout: [ROLE.CASHIER, ROLE.SUPERVISOR, ROLE.GM],
  sales: [ROLE.CASHIER, ROLE.SUPERVISOR, ROLE.GM],
  voids: [ROLE.SUPERVISOR, ROLE.GM],
  reports: [ROLE.SUPERVISOR, ROLE.GM],
  stock: [ROLE.STORE, ROLE.GM],
  stockIn: [ROLE.STORE, ROLE.GM],
  expiry: [ROLE.STORE, ROLE.SUPERVISOR, ROLE.GM],
  products: [ROLE.STORE, ROLE.GM],
  staff: [ROLE.GM],
  branches: [ROLE.GM],
} satisfies Record<string, readonly Role[]>
