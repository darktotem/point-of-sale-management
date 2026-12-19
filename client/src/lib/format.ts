const money = new Intl.NumberFormat('en-KE', { style: 'currency', currency: 'KES' })
const dateOnly = new Intl.DateTimeFormat('en-KE', { dateStyle: 'medium' })
const dateTime = new Intl.DateTimeFormat('en-KE', { dateStyle: 'medium', timeStyle: 'short' })

/** Display only. Totals are always computed by the server. */
export function formatMoney(value: string | number | null | undefined): string {
  if (value === null || value === undefined || value === '') return '—'
  return money.format(Number(value))
}

/** Accepts "2026-12-20" (expiry dates) or a full ISO timestamp. */
export function formatDate(value: string | null | undefined): string {
  if (!value) return '—'
  return dateOnly.format(new Date(value.length === 10 ? `${value}T00:00:00` : value))
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) return '—'
  return dateTime.format(new Date(value))
}

/** Today's date as YYYY-MM-DD in the browser's local time (for date inputs). */
export function todayISO(): string {
  return new Date().toLocaleDateString('en-CA')
}
