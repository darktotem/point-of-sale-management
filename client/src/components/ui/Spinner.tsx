interface SpinnerProps {
  label?: string
  fullPage?: boolean
}

/**
 * Static placeholder (no spinning). It fades in only after 200ms, so quick loads never flash it.
 * The name is kept so existing pages don't change.
 */
export function Spinner({ label = 'Loading', fullPage = false }: SpinnerProps) {
  return (
    <div className={fullPage ? 'skeleton skeleton-page' : 'skeleton'} role="status" aria-label={label}>
      <span />
      <span />
      <span />
    </div>
  )
}
