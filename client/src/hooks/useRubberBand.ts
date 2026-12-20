import { useEffect, useRef } from 'react'

/**
 * Drag-scrolling for a sideways-scrolling strip. Pull past either end and the content
 * stretches with growing resistance, then springs back: the edge feels like an edge.
 * `scroller` is the element with overflow-x; `track` is the element inside it that moves.
 */
export function useRubberBand<S extends HTMLElement, T extends HTMLElement>() {
  const scroller = useRef<S>(null)
  const track = useRef<T>(null)

  useEffect(() => {
    const outer = scroller.current
    const inner = track.current
    if (!outer || !inner) return

    let startX = 0
    let startScroll = 0
    let dragging = false
    let moved = false

    const stretch = (over: number) => 56 * (1 - Math.exp(-over / 140))

    function down(event: PointerEvent) {
      if (event.pointerType === 'mouse' && event.button !== 0) return
      startX = event.clientX
      startScroll = outer!.scrollLeft
      dragging = true
      moved = false
    }

    function move(event: PointerEvent) {
      if (!dragging) return
      const dx = event.clientX - startX
      if (!moved && Math.abs(dx) < 6) return
      if (!moved) {
        moved = true
        outer!.setPointerCapture(event.pointerId)
        inner!.classList.remove('rubber-release')
      }
      const max = outer!.scrollWidth - outer!.clientWidth
      if (max <= 0) return
      const wanted = startScroll - dx
      let offset = 0
      if (wanted < 0) {
        outer!.scrollLeft = 0
        offset = stretch(-wanted)
      } else if (wanted > max) {
        outer!.scrollLeft = max
        offset = -stretch(wanted - max)
      } else {
        outer!.scrollLeft = wanted
      }
      inner!.style.transform = offset ? `translateX(${offset}px)` : ''
    }

    function up() {
      if (!dragging) return
      dragging = false
      inner!.classList.add('rubber-release')
      inner!.style.transform = ''
    }

    // A drag must not also count as a click on whatever was under the pointer.
    function click(event: MouseEvent) {
      if (moved) {
        event.preventDefault()
        event.stopPropagation()
        moved = false
      }
    }

    outer.addEventListener('pointerdown', down)
    outer.addEventListener('pointermove', move)
    outer.addEventListener('pointerup', up)
    outer.addEventListener('pointercancel', up)
    outer.addEventListener('click', click, true)
    return () => {
      outer.removeEventListener('pointerdown', down)
      outer.removeEventListener('pointermove', move)
      outer.removeEventListener('pointerup', up)
      outer.removeEventListener('pointercancel', up)
      outer.removeEventListener('click', click, true)
    }
  }, [])

  return { scroller, track }
}
