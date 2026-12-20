import { STORAGE_KEYS } from '@/lib/constants'

// Storage can throw (private windows, blocked site data), so every call is guarded.
export const tokenStorage = {
  get(): string | null {
    try {
      return localStorage.getItem(STORAGE_KEYS.token)
    } catch {
      return null
    }
  },
  set(token: string) {
    try {
      localStorage.setItem(STORAGE_KEYS.token, token)
    } catch {
      /* session just won't survive a refresh */
    }
  },
  clear() {
    try {
      localStorage.removeItem(STORAGE_KEYS.token)
    } catch {
      /* nothing to clear */
    }
  },
}
