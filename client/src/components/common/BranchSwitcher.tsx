import { useQuery } from '@tanstack/react-query'
import { adminApi } from '@/api/admin.api'
import { useBranchScope } from '@/hooks/useBranchScope'

/** General manager only: pick one branch, or "All branches" for the unified view. */
export function BranchSwitcher() {
  const { branchId, setBranchId } = useBranchScope()
  const { data: branches } = useQuery({ queryKey: ['branches'], queryFn: adminApi.listBranches })

  return (
    <label className="branch-switcher">
      <span>Branch</span>
      <select value={branchId ?? ''} onChange={(event) => setBranchId(event.target.value === '' ? null : Number(event.target.value))}>
        <option value="">All branches</option>
        {branches?.map((branch) => (
          <option key={branch.id} value={branch.id}>
            {branch.name}
          </option>
        ))}
      </select>
    </label>
  )
}
