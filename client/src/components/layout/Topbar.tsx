import { BranchSwitcher } from '@/components/common/BranchSwitchers'
import { Button } from '@/components/ui/Button'
import { useAuth } from '@/features/auth/useAuth'
import { useBranchScope } from '@/hooks/useBranchScope'
import { useOnlineStatus } from '@/hooks/useOnlineStatus'
import { ROLE_LABELS } from '@/lib/roles'

export function Topbar() {
  const { user, logout } = useAuth()
  const { canSwitch } = useBranchScope()
  const online = useOnlineStatus()
  if (!user) return null

  return (
    <header className="topbar">
      <div className="topbar-left">
        {canSwitch ? <BranchSwitcher /> : <strong>{user.branch_name ?? 'No branch'}</strong>}
        {!online && <span className="offline-pill">Offline</span>}
      </div>
      <div className="topbar-right">
        <span className="topbar-user">
          {user.name} · {ROLE_LABELS[user.role]}
        </span>
        <Button variant="secondary" onClick={logout}>
          Sign out
        </Button>
      </div>
    </header>
  )
}
