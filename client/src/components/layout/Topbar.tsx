import { Link } from 'react-router-dom'
import { BranchSwitcher } from '@/components/common/BranchSwitchers'
import { Badge } from '@/components/ui/Badge'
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
          <Link to={PATHS.account}>
            <Badge tone="orange">Set up authenticator</Badge>
          </Link>
        )}
        <Link to={PATHS.account} className="text-sm topbar-user">
          {user.name} · {ROLE_LABELS[user.role]}
        </Link>
        <Button variant="secondary" onClick={logout}>
          Sign out
        </Button>
      </div>
    </div>
  )
}
