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
      <main className="container page" key={pathname}>
        <Outlet />
      </main>
    </div>
  )
}

