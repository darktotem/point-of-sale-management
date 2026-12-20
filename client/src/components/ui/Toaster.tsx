import { CircleAlert, CircleCheck, Info, X } from 'lucide-react'
import { useSyncExternalStore } from 'react'
import { dismiss, getToasts, subscribe, type ToastTone } from '@/lib/toast'

const ICONS = { success: CircleCheck, error: CircleAlert, info: Info } satisfies Record<ToastTone, unknown>

/** Newest toast sits in front; older ones peek out behind it. Hover to spread the stack. */
export function Toaster() {
  const toasts = useSyncExternalStore(subscribe, getToasts)
  const live = toasts.filter((t) => !t.leaving)

  return (
    <div className="toasts" role="region" aria-label="Notifications">
      {toasts.map((t) => {
        const Icon = ICONS[t.tone]
        const depth = live.length - 1 - live.indexOf(t) // 0 = newest
        return (
          <div
            key={t.id}
            role={t.tone === 'error' ? 'alert' : 'status'}
            className={`toast toast-${t.tone}${t.leaving ? ' leaving' : ''}`}
            style={{ '--depth': Math.max(depth, 0) } as React.CSSProperties}
          >
            <Icon size={18} aria-hidden="true" />
            <span>{t.message}</span>
            <button type="button" className="toast-close" aria-label="Dismiss" onClick={() => dismiss(t.id)}>
              <X size={16} aria-hidden="true" />
            </button>
          </div>
        )
      })}
    </div>
  )
}
