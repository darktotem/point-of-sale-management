interface SpinnerProps {
  label?: string
  fullPage?: boolean
}

export function Spinner({ label = 'Loading…', fullPage = false }: SpinnerProps) {
  return (
    <div className={fullPage ? 'spinner-wrap spinner-page' : 'spinner-wrap'} role="status">
      <span className="spinner" aria-hidden="true" />
      <span>{label}</span>
    </div>
  )
}
