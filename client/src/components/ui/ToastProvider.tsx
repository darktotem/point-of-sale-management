import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { CircleAlert, CircleCheck, Info, X } from 'lucide-react'
import { ToastContext, type Toaster } from './toast-context'

type Tone = 'success' | 'error' | 'info'
interface ToastItem {
  id: number
  tone: Tone
  message: string
  leaving: boolean
}

const MAX_VISIBLE = 4
const LIFETIME_MS = 4500

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<ToastItem[]>([])
  const nextId = useRef(1)
  const lastButton = useRef<Element | null>(null)
  const layer = useRef<HTMLDivElement>(null)

  // Remember which button was pressed last, so a success can pulse it.
  useEffect(() => {
    const remember = (event: Event) => {
      lastButton.current = event.target instanceof Element ? event.target.closest('.btn') : null
    }
    document.addEventListener('click', remember, true)
    return () => document.removeEventListener('click', remember, true)
  }, [])

  const api = useMemo<Toaster>(() => {
    function dismiss(id: number) {
      setToasts((list) => list.map((t) => (t.id === id ? { ...t, leaving: true } : t)))
      window.setTimeout(() => setToasts((list) => list.filter((t) => t.id !== id)), 280)
    }

    function push(tone: Tone, message: string) {
      const id = nextId.current++
      setToasts((list) => [...list.slice(-(MAX_VISIBLE - 1)), { id, tone, message, leaving: false }])
      window.setTimeout(() => dismiss(id), LIFETIME_MS)

      if (tone === 'success') {
        const button = lastButton.current
        if (button instanceof HTMLElement && button.isConnected) {
          button.classList.remove('pulse')
          void button.offsetWidth // restart the animation
          button.classList.add('pulse')
          button.addEventListener('animationend', () => button.classList.remove('pulse'), { once: true })
        }
      }
    }

    return { success: (m) => push('success', m), error: (m) => push('error', m), info: (m) => push('info', m) }
  }, [])

  // Keep the toasts in the browser's top layer, re-raised on every new toast, so an open dialog's
  // blurred backdrop never covers them.
  useEffect(() => {
    const element = layer.current
    if (!element || toasts.length === 0 || !element.showPopover) return
    // After a tick, so it also lands above a dialog that opened in the same moment.
    const timer = window.setTimeout(() => {
      if (element.matches(':popover-open')) element.hidePopover()
      element.showPopover()
    }, 30)
    return () => window.clearTimeout(timer)
  }, [toasts.length])

  function close(id: number) {
    setToasts((list) => list.map((t) => (t.id === id ? { ...t, leaving: true } : t)))
    window.setTimeout(() => setToasts((list) => list.filter((t) => t.id !== id)), 280)
  }

  return (
    <ToastContext.Provider value={api}>
      {children}
      <div className="toasts" role="status" aria-live="polite" popover="manual" ref={layer}>
        {toasts.map((toast) => (
          <div key={toast.id} className="toast" data-leaving={toast.leaving}>
            {toast.tone === 'success' && <CircleCheck className="icon icon-ok" aria-hidden="true" />}
            {toast.tone === 'error' && <CircleAlert className="icon icon-bad" aria-hidden="true" />}
            {toast.tone === 'info' && <Info className="icon" aria-hidden="true" />}
            <span className="toast-message">{toast.message}</span>
            <button type="button" className="toast-close" aria-label="Dismiss" onClick={() => close(toast.id)}>
              <X className="icon" />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}
