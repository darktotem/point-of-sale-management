import { NavLink } from 'react-router-dom'
import { useAuth } from '@/features/auth/useAuth'
import { useRubberBand } from '@/hooks/useRubberBand'
import { NAV_ITEMS } from '@/lib/navigation'

export function PillNav() {
  const { user } = useAuth()
  const { scroller, track } = useRubberBand<HTMLElement, HTMLDivElement>()
  if (!user) return null

  return (
    <nav className="pills" aria-label="Main" ref={scroller}>
      <div className="pills-track rubber" ref={track}>
        {NAV_ITEMS.filter((item) => item.allow.includes(user.role)).map((item) => (
          <NavLink key={item.to} to={item.to} className={({ isActive }) => (isActive ? 'pill active' : 'pill')} draggable={false}>
            {item.label}
          </NavLink>
        ))}
      </div>
    </nav>
  )
}
