import { Outlet, useLocation } from 'react-router-dom'
import { PillNav } from './PillNav'
import { Topbar } from './Topbar'

export function AppShell() {
  const { pathname } = useLocation()
  return (
    <div>
      <header className="app-header">
        <div className="container">
          <Topbar />
          <PillNav />
        </div>
      </header>
      {/* Keyed by path: each page opens with the mask reveal. */}
      <main className="container page reveal" key={pathname}>
        <Outlet />
      </main>
    </div>
  )
}
