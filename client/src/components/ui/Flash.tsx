import { useEffect, useRef, type ReactNode } from 'react'

/** Wrap a value that can change on its own: when `value` changes, it is highlighted briefly. */
export function Flash({ value, children }: { value: unknown; children: ReactNode }) {
  const ref = useRef<HTMLSpanElement>(null)
  const previous = useRef(value)

  useEffect(() => {
    if (Object.is(previous.current, value)) return
    previous.current = value
    const element = ref.current
    if (!element) return
    element.classList.remove('flash')
    void element.offsetWidth
    element.classList.add('flash')
  }, [value])

  return <span ref={ref}>{children}</span>
}
