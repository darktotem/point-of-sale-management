import { useState, type ReactNode } from 'react'
import { useAuth } from '@/features/auth/useAuth'
import { BranchScopeContext } from '@/hooks/useBranchScope'
import { STORAGE_KEYS } from '@/lib/constants'
import { ROLE } from '@/lib/roles'

function readStoredBranch(): number | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEYS.branch)
    return raw ? Number(raw) : null
  } catch {
    return null
  }
}

function storeBranch(id: number | null) {
  try {
    if (id === null) localStorage.removeItem(STORAGE_KEYS.branch)
    else localStorage.setItem(STORAGE_KEYS.branch, String(id))
  } catch {
    /* choice just won't be remembered */
  }
}

export function BranchScopeProvider({ children }: { children: ReactNode }) {
  const { user } = useAuth()
  const [selected, setSelected] = useState<number | null>(readStoredBranch)

  const canSwitch = user?.role === ROLE.GM

  function setBranchId(id: number | null) {
    setSelected(id)
    storeBranch(id)
  }

  return (
    <BranchScopeContext
      value={{
        canSwitch,
        branchId: canSwitch ? selected : (user?.branch_id ?? null),
        queryBranchId: canSwitch ? (selected ?? undefined) : undefined,
        setBranchId,
      }}
    >
      {children}
    </BranchScopeContext>
  )
}
