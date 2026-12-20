import type { ReactNode } from 'react'

/** A small labelled group inside a form (chunking: a long form reads as a few short steps). */
export function FormSection({ title, children }: { title: string; children: ReactNode }) {
  return (
    <fieldset className="fieldset">
      <legend>{title}</legend>
      {children}
    </fieldset>
  )
}
