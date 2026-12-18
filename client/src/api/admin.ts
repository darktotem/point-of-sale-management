import { request } from './client'
import type { Branch, Page, PageParams, Role, User } from './types'

export interface BranchInput {
  name: string
  location?: string | null
}

export interface UserInput {
  name: string
  email: string
  phone?: string | null
  password: string
  role: Role
  branch_id?: number | null // required for every role except general_manager
}

export type UserUpdate = Partial<Omit<UserInput, 'email'>> & { is_active?: boolean }

export const adminApi = {
  listBranches: () => request<Branch[]>('/branches'),
  createBranch: (input: BranchInput) => request<Branch>('/branches', { method: 'POST', body: input }),
  updateBranch: (id: number, input: Partial<BranchInput> & { is_active?: boolean }) =>
    request<Branch>(`/branches/${id}`, { method: 'PATCH', body: input }),

  listUsers: (params: PageParams & { role?: Role; branch_id?: number } = {}) =>
    request<Page<User>>('/users', { query: params }),
  createUser: (input: UserInput) => request<User>('/users', { method: 'POST', body: input }),
  updateUser: (id: number, input: UserUpdate) => request<User>(`/users/${id}`, { method: 'PATCH', body: input }),
  resetTotp: (id: number) => request<User>(`/users/${id}/reset-totp`, { method: 'POST' }),
}
