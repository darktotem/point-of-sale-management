import { useEffect, useState, type ReactNode } from 'react'

interface ExpandProps {
  open: boolean
  /** Grow in on first render instead of appearing already open. */
  appear?: boolean
  children: ReactNode
}

/** Height-animated show/hide. Closed content is inert (not focusable, not read out). */
export function Expand({ open, appear = false, children }: ExpandProps) {
  const [mounted, setMounted] = useState(!appear)
  useEffect(() => {
    if (mounted) return
    const frame = requestAnimationFrame(() => setMounted(true))
    return () => cancelAnimationFrame(frame)
  }, [mounted])

  const isOpen = open && mounted
  return (
    <div className="expand" data-open={isOpen} inert={!isOpen}>
      <div className="expand-inner">
        <div className="expand-pad">{children}</div>
      </div>
    </div>
  )
}
