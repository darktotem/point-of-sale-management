import { formatMoney } from '@/lib/format'

export function Money({ value }: { value: string | number | null | undefined }) {
  return <span className="money">{formatMoney(value)}</span>
}
