import type { Role } from '@/api/types'
import { PATHS } from '@/routes/paths'
import { ACCESS, ROLE } from './roles'

export interface NavItem {
  label: string
  to: string
  allow: readonly Role[]
}

export const NAV_ITEMS: NavItem[] = [
  { label: 'Checkout', to: PATHS.checkout, allow: ACCESS.checkout },
  { label: 'Dashboard', to: PATHS.reports, allow: ACCESS.reports },
  { label: 'Sales', to: PATHS.sales, allow: ACCESS.sales },
  { label: 'Voids', to: PATHS.voids, allow: ACCESS.voids },
  { label: 'Stock', to: PATHS.stock, allow: ACCESS.stock },
  { label: 'Receive', to: PATHS.stockIn, allow: ACCESS.stockIn },
  { label: 'Expiry', to: PATHS.expiry, allow: ACCESS.expiry },
  { label: 'Products', to: PATHS.products, allow: ACCESS.products },
  { label: 'Staff', to: PATHS.staff, allow: ACCESS.staff },
  { label: 'Branches', to: PATHS.branches, allow: ACCESS.branches },
]

/** Where each role lands after login. Must be a page that role is allowed to open. */
export function homePathFor(role: Role): string {
  switch (role) {
    case ROLE.CASHIER:
      return PATHS.checkout
    case ROLE.STOCK:
      return PATHS.stock
    case ROLE.SUPERVISOR:
      return PATHS.voids
    case ROLE.GM:
      return PATHS.reports
  }
}
