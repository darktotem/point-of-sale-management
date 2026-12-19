import type { ReactNode } from 'react'

export function Card({ children, flush = false }: { children: ReactNode; flush?: boolean }) {
  return <section className={flush ? 'card card-flush' : 'card'}>{children}</section>
}
