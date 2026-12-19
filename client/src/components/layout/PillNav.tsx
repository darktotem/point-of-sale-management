import { NavLink } from 'react-router-dom'
import { useAuth } from '@/features/auth/useAuth'
import { NAV_ITEMS } from '@/lib/navigation'

export function PillNav() {
  const { user } = useAuth()
  if (!user) return null

  return (
    <nav className="pills" aria-label="Main">
      {NAV_ITEMS.filter((item) => item.allow.includes(user.role)).map((item) => (
        <NavLink key={item.to} to={item.to} className={({ isActive }) => (isActive ? 'pill active' : 'pill')}>
          {item.label}
        </NavLink>
      ))}
    </nav>
  )
}
