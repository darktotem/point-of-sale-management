import { useLayoutEffect, useRef, useState, type KeyboardEvent, type PointerEvent, type ReactNode } from 'react'
import { GripVertical } from 'lucide-react'

export interface SortableItem {
  id: string
  label: string
  node: ReactNode
}

function loadOrder(key: string): string[] {
  try {
    const saved: unknown = JSON.parse(localStorage.getItem(key) ?? '[]')
    return Array.isArray(saved) ? saved.filter((v): v is string => typeof v === 'string') : []
  } catch {
    return []
  }
}

/** Cards the person can rearrange. The chosen order is remembered on this device. */
export function SortableGrid({ items, storageKey }: { items: SortableItem[]; storageKey: string }) {
  const [saved, setSaved] = useState(() => loadOrder(storageKey))
  const [dragId, setDragId] = useState<string | null>(null)
  const container = useRef<HTMLDivElement>(null)
  const elements = useRef(new Map<string, HTMLDivElement>())
  const rects = useRef(new Map<string, DOMRect>())
  const grab = useRef({ x: 0, y: 0 })

  const known = items.map((i) => i.id)
  const order = [...saved.filter((id) => known.includes(id)), ...known.filter((id) => !saved.includes(id))]
  const byId = new Map(items.map((i) => [i.id, i]))

  // Neighbours slide to their new places instead of jumping (FLIP).
  useLayoutEffect(() => {
    for (const [id, element] of elements.current) {
      const before = rects.current.get(id)
      const after = element.getBoundingClientRect()
      rects.current.set(id, after)
      if (!before || id === dragId) continue
      const dx = before.left - after.left
      const dy = before.top - after.top
      if (dx || dy) element.animate({ transform: [`translate(${dx}px, ${dy}px)`, 'none'] }, { duration: 200, easing: 'cubic-bezier(0.2, 0.7, 0.2, 1)' })
    }
  })

  function commit(next: string[]) {
    setSaved(next)
    try {
      localStorage.setItem(storageKey, JSON.stringify(next))
    } catch {
      /* not remembered */
    }
  }

  function moveTo(id: string, index: number) {
    const without = order.filter((x) => x !== id)
    without.splice(Math.max(0, Math.min(index, without.length)), 0, id)
    commit(without)
  }

  function onDown(event: PointerEvent<HTMLButtonElement>, id: string) {
    const element = elements.current.get(id)
    if (!element) return
    event.currentTarget.setPointerCapture(event.pointerId)
    const box = element.getBoundingClientRect()
    grab.current = { x: event.clientX - box.left, y: event.clientY - box.top }
    setDragId(id)
  }

  function onMove(event: PointerEvent<HTMLButtonElement>, id: string) {
    if (dragId !== id) return
    const element = elements.current.get(id)
    const box = container.current?.getBoundingClientRect()
    if (!element || !box) return

    // follow the pointer
    const x = event.clientX - box.left - grab.current.x - element.offsetLeft
    const y = event.clientY - box.top - grab.current.y - element.offsetTop
    element.style.translate = `${x}px ${y}px`

    // swap places when the pointer crosses another card
    for (const [otherId, other] of elements.current) {
      if (otherId === id) continue
      const r = other.getBoundingClientRect()
      if (event.clientX > r.left && event.clientX < r.right && event.clientY > r.top && event.clientY < r.bottom) {
        const index = order.indexOf(otherId)
        if (index !== order.indexOf(id)) moveTo(id, index)
        break
      }
    }
  }

  function onUp(id: string) {
    const element = elements.current.get(id)
    if (element) {
      element.style.transition = 'translate 220ms cubic-bezier(0.2, 0.7, 0.2, 1)'
      element.style.translate = ''
      window.setTimeout(() => (element.style.transition = ''), 240)
    }
    setDragId(null)
  }

  function onKey(event: KeyboardEvent, id: string) {
    const index = order.indexOf(id)
    if (event.key === 'ArrowLeft' || event.key === 'ArrowUp') {
      event.preventDefault()
      moveTo(id, index - 1)
    } else if (event.key === 'ArrowRight' || event.key === 'ArrowDown') {
      event.preventDefault()
      moveTo(id, index + 1)
    }
  }

  return (
    <div className="sortable" ref={container}>
      {order.map((id) => {
        const item = byId.get(id)
        if (!item) return null
        return (
          <div
            key={id}
            ref={(el) => {
              if (el) elements.current.set(id, el)
              else elements.current.delete(id)
            }}
            className={dragId === id ? 'sortable-item lifted' : 'sortable-item'}
          >
            {item.node}
            <button
              type="button"
              className="grip"
              aria-label={`Move ${item.label}. Use the arrow keys, or drag.`}
              onPointerDown={(e) => onDown(e, id)}
              onPointerMove={(e) => onMove(e, id)}
              onPointerUp={() => onUp(id)}
              onPointerCancel={() => onUp(id)}
              onKeyDown={(e) => onKey(e, id)}
            >
              <GripVertical className="icon" />
            </button>
          </div>
        )
      })}
    </div>
  )
}
