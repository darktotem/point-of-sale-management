import { useQuery } from '@tanstack/react-query'
import { adminApi } from '@/api/admin.api'
import { useAuth } from '@/features/auth/useAuth'
import { ROLE } from '@/lib/roles'

/** id -> name. Only the general manager can list branches; others get an empty map. */
export function useBranchNames(): Map<number, string> {
  const { user } = useAuth()
  const { data } = useQuery({
    queryKey: ['branches'],
    queryFn: adminApi.listBranches,
    enabled: user?.role === ROLE.GM,
  })
  return new Map((data ?? []).map((branch) => [branch.id, branch.name]))
}
