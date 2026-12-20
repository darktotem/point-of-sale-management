import { ChevronDown } from 'lucide-react'
import { useId, useState, type ReactNode } from 'react'

/** A section that opens smoothly. Keeps secondary information out of the way until it's wanted. */
export function Disclosure({ title, children, defaultOpen = false }: { title: string; children: ReactNode; defaultOpen?: boolean }) {
  const [open, setOpen] = useState(defaultOpen)
  const id = useId()
  return (
    <section className="disclosure">
      <button type="button" className="disclosure-head" aria-expanded={open} aria-controls={id} onClick={() => setOpen(!open)}>
        <h2>{title}</h2>
        <ChevronDown size={20} aria-hidden="true" className="chevron" />
      </button>
      <div id={id} className={`disclosure-body${open ? ' open' : ''}`} inert={!open}>
        <div>{children}</div>
      </div>
    </section>
  )
}
