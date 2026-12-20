// A tiny store so any code (including query callbacks) can show a toast.
export type ToastTone = 'success' | 'error' | 'info'

export interface ToastItem {
  id: number
  tone: ToastTone
  message: string
  leaving: boolean
}

const MAX_VISIBLE = 4
const LIFETIME_MS = 4500
const EXIT_MS = 200

let items: ToastItem[] = []
let nextId = 1
const listeners = new Set<() => void>()

function emit() {
  listeners.forEach((listener) => listener())
}

function push(tone: ToastTone, message: string) {
  const id = nextId++
  items = [...items, { id, tone, message, leaving: false }].slice(-MAX_VISIBLE)
  emit()
  setTimeout(() => dismiss(id), LIFETIME_MS)
}

export function dismiss(id: number) {
  if (!items.some((t) => t.id === id && !t.leaving)) return
  items = items.map((t) => (t.id === id ? { ...t, leaving: true } : t))
  emit()
  setTimeout(() => {
    items = items.filter((t) => t.id !== id)
    emit()
  }, EXIT_MS)
}

export const toast = {
  success: (message: string) => push('success', message),
  error: (message: string) => push('error', message),
  info: (message: string) => push('info', message),
}

export function subscribe(listener: () => void) {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

export function getToasts() {
  return items
}
