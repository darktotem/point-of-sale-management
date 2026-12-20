import { NavLink } from 'react-router-dom'
import { PATHS } from '@/routes/paths'

const TABS = [
  { label: 'In stock', to: PATHS.stock },
  { label: 'Batches', to: PATHS.batches },
  { label: 'Movements', to: PATHS.movements },
]

export function StockTabs() {
  return (
    <nav className="tabs" aria-label="Stock views">
      {TABS.map((tab) => (
        <NavLink key={tab.to} to={tab.to} end className={({ isActive }) => (isActive ? 'tab active' : 'tab')}>
          {tab.label}
        </NavLink>
      ))}
    </nav>
  )
}
