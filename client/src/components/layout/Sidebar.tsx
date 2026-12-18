import { NavLink } from 'react-router-dom'
import { useAuth } from '@/features/auth/useAuth'
import { NAV_ITEMS } from '@/lib/navigation'

export function Sidebar() {
  const { user } = useAuth()
  if (!user) return null

  return (
    <nav className="sidebar" aria-label="Main">
      <div className="sidebar-brand">POS</div>
      <ul>
        {NAV_ITEMS.filter((item) => item.allow.includes(user.role)).map((item) => (
          <li key={item.to}>
            <NavLink to={item.to} end className={({ isActive }) => (isActive ? 'nav-link active' : 'nav-link')}>
              {item.label}
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  )
}
