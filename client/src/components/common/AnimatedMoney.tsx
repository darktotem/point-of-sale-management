import { Odometer } from '@/components/ui/Odometer'
import { formatMoney } from '@/lib/format'

export function AnimatedMoney({ value }: { value: string | number | null | undefined }) {
  return <Odometer value={formatMoney(value)} />
}
