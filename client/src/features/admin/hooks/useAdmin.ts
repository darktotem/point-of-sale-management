import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { adminApi, type BranchInput, type UserInput, type UserUpdate } from '@/api/admin.api'

export function useBranches() {
  return useQuery({ queryKey: ['branches'], queryFn: adminApi.listBranches })
}

export function useSaveBranch() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, input }: { id?: number; input: Partial<BranchInput> & { is_active?: boolean } }) =>
      id ? adminApi.updateBranch(id, input) : adminApi.createBranch(input as BranchInput),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['branches'] }),
  })
}

export function useUsers(page: number) {
  return useQuery({ queryKey: ['users', { page }], queryFn: () => adminApi.listUsers({ page, per_page: 20 }), placeholderData: keepPreviousData })
}

export function useSaveUser() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, input }: { id?: number; input: UserUpdate | UserInput }) =>
      id ? adminApi.updateUser(id, input as UserUpdate) : adminApi.createUser(input as UserInput),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['users'] }),
  })
}

export function useResetTotp() {
  const queryClient = useQueryClient()
  return useMutation({ mutationFn: adminApi.resetTotp, onSuccess: () => queryClient.invalidateQueries({ queryKey: ['users'] }) })
}
