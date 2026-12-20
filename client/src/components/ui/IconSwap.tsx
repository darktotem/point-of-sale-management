import type { ReactNode } from 'react'

/** Two icons stacked; flipping `second` crossfades them with a blur. */
export function IconSwap({ first, second, showSecond }: { first: ReactNode; second: ReactNode; showSecond: boolean }) {
  return (
    <span className="icon-swap" aria-hidden="true">
      <span data-on={!showSecond}>{first}</span>
      <span data-on={showSecond}>{second}</span>
    </span>
  )
}
