import { Navigate, Outlet, useLocation } from 'react-router-dom'
import type { Role } from '@/api/types'
import { Spinner } from '@/components/ui/Spinner'
import { useAuth } from '@/features/auth/useAuth'
import { homePathFor } from '@/lib/navigation'
import { PATHS } from './paths'

interface ProtectedRouteProps {
  /** Roles allowed here. Omit to allow any logged-in user. */
  allow?: readonly Role[]
}

export function ProtectedRoute({ allow }: ProtectedRouteProps) {
  const { user, status } = useAuth()
  const location = useLocation()

  if (status === 'loading') return <Spinner label="Checking your session…" fullPage />
  if (!user) return <Navigate to={PATHS.login} replace state={{ from: location }} />
  if (allow && !allow.includes(user.role)) return <Navigate to={homePathFor(user.role)} replace />

  return <Outlet />
}
