import { useState } from 'react'
import { flushSync } from 'react-dom'
import { applyTheme, currentTheme, type Theme } from '@/lib/theme'

/** Light/dark toggle. The new theme wipes across the screen from the button that was pressed. */
export function useTheme() {
  const [theme, setTheme] = useState<Theme>(currentTheme)

  async function toggle(origin?: HTMLElement | null) {
    const next: Theme = theme === 'dark' ? 'light' : 'dark'
    const change = () => {
      applyTheme(next)
      setTheme(next)
    }

    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    if (!document.startViewTransition || reduced) return change()

    const box = origin?.getBoundingClientRect()
    const x = box ? box.left + box.width / 2 : window.innerWidth / 2
    const y = box ? box.top + box.height / 2 : 0
    const radius = Math.hypot(Math.max(x, window.innerWidth - x), Math.max(y, window.innerHeight - y))

    const transition = document.startViewTransition(() => flushSync(change))
    await transition.ready
    document.documentElement.animate(
      { clipPath: [`circle(0px at ${x}px ${y}px)`, `circle(${radius}px at ${x}px ${y}px)`] },
      { duration: 550, easing: 'cubic-bezier(0.4, 0, 0.2, 1)', pseudoElement: '::view-transition-new(root)' },
    )
  }

  return { theme, toggle }
}
