import { Link } from 'react-router-dom'
import { LogOut, ShieldAlert, UserRound } from 'lucide-react'
import { BranchSwitcher } from '@/components/common/BranchSwitchers'
import { ThemeToggle } from '@/components/common/ThemeToggle'
import { Button } from '@/components/ui/Button'
import { useAuth } from '@/features/auth/useAuth'
import { useBranchScope } from '@/hooks/useBranchScope'
import { useOnlineStatus } from '@/hooks/useOnlineStatus'
import { ROLE, ROLE_LABELS } from '@/lib/roles'
import { PATHS } from '@/routes/paths'

export function Topbar() {
  const { user, logout } = useAuth()
  const { canSwitch } = useBranchScope()
  const online = useOnlineStatus()
  if (!user) return null

  const needsAuthenticator = (user.role === ROLE.SUPERVISOR || user.role === ROLE.GM) && !user.has_totp

  return (
    <div className="topbar">
      <span className="brand">POS</span>
      {!online && <span className="offline-pill">Offline</span>}
      <div className="topbar-group">
        {canSwitch ? <BranchSwitcher /> : <span className="text-sm muted">{user.branch_name}</span>}
        {needsAuthenticator && (
          <Link to={PATHS.account} className="topbar-link attention">
            <ShieldAlert className="icon" aria-hidden="true" />
            Set up authenticator
          </Link>
        )}
        <Link to={PATHS.account} className="topbar-link" title={ROLE_LABELS[user.role]}>
          <UserRound className="icon" aria-hidden="true" />
          <span className="topbar-user">{user.name}</span>
        </Link>
        <ThemeToggle />
        <Button variant="ghost" className="btn-icon" onClick={logout} aria-label="Sign out" title="Sign out">
          <LogOut className="icon" />
        </Button>
      </div>
    </div>
  )
}
