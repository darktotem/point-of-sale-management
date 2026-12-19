// Money is handled as whole cents (integers) on the client. Never use float math on prices.

/** "60.00" -> 6000 */
export function toCents(value: string): number {
  const [whole = '0', fraction = ''] = value.trim().split('.')
  return Number(whole) * 100 + Number(`${fraction}00`.slice(0, 2))
}

/** 6000 -> "60.00" */
export function fromCents(cents: number): string {
  return `${Math.floor(cents / 100)}.${String(cents % 100).padStart(2, '0')}`
}

/** What a person typed ("1,200", "50.5") -> cents, or null if it isn't a valid amount. */
export function parseAmount(input: string): number | null {
  const cleaned = input.replace(/,/g, '').trim()
  if (!/^\d+(\.\d{1,2})?$/.test(cleaned)) return null
  return toCents(cleaned)
}
