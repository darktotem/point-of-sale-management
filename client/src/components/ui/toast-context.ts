import { createContext, useContext } from 'react'

export interface Toaster {
  success: (message: string) => void
  error: (message: string) => void
  info: (message: string) => void
}

export const ToastContext = createContext<Toaster | null>(null)

export function useToast(): Toaster {
  const context = useContext(ToastContext)
  if (context === null) throw new Error('useToast must be used inside <ToastProvider>.')
  return context
}
