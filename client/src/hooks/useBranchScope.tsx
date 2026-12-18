import { createContext, useContext } from 'react'

export interface BranchScope {
  /** Only the general manager can switch branches. */
  canSwitch: boolean
  /** Selected branch (general manager) or the user's own branch. null = all branches. */
  branchId: number | null
  /** Value to pass as `branch_id` to the API. undefined = let the server decide. */
  queryBranchId: number | undefined
  setBranchId: (id: number | null) => void
}

export const BranchScopeContext = createContext<BranchScope | null>(null)

export function useBranchScope(): BranchScope {
  const context = useContext(BranchScopeContext)
  if (context === null) throw new Error('useBranchScope must be used inside <BranchScopeProvider>.')
  return context
}
