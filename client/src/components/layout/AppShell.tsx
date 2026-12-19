import { Outlet } from 'react-router-dom'
import { PillNav } from './PillNav'
import { Topbar } from './Topbar'

export function AppShell() {
  return (
    <div>
      <header className="app-header">
        <div className="container">
          <Topbar />
          <PillNav />
        </div>
      </header>
      <main className="container page">
        <Outlet />
      </main>
    </div>
  )
}

