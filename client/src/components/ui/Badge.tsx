import type { ReactNode } from 'react'

export type BadgeTone = 'neutral' | 'green' | 'yellow' | 'orange' | 'red'

export function Badge({ tone = 'neutral', children }: { tone?: BadgeTone; children: ReactNode }) {
  return <span className={`badge badge-${tone}`}>{children}</span>
}
