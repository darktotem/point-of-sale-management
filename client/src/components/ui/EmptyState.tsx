import type { ReactNode } from 'react'

interface EmptyStateProps {
  title: string
  message?: string
  children?: ReactNode
}

export function EmptyState({ title, message, children }: EmptyStateProps) {
  return (
    <section className="empty-state stack">
      <h1>{title}</h1>
      {message && <p>{message}</p>}
      {children}
    </section>
  )
}
