import type { ExpiryTier } from '@/api/types'

export const STORAGE_KEYS = {
  token: 'pos.token',
  branch: 'pos.branch',
} as const

export const TIER_ORDER: ExpiryTier[] = ['red', 'orange', 'yellow', 'green', 'none']

export const TIER_LABELS: Record<ExpiryTier, string> = {
  red: 'Expired',
  orange: 'Expires very soon',
  yellow: 'Expires soon',
  green: 'Fresh',
  none: 'No expiry',
}

export const MOVEMENT_LABELS: Record<string, string> = {
  received: 'Received',
  sold: 'Sold',
  void_return: 'Returned (void)',
  write_off_expired: 'Written off: expired',
  write_off_damaged: 'Written off: damaged',
  transfer_out: 'Transferred out',
  transfer_in: 'Transferred in',
  adjustment: 'Adjustment',
}
