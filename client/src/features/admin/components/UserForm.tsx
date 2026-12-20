import { useState, type FormEvent } from 'react'
import { fieldErrors } from '@/api/client'
import type { Role, User } from '@/api/types'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Checkbox } from '@/components/ui/Checkbox'
import { FormSection } from '@/components/ui/FormSection'
import { Input } from '@/components/ui/Input'
import { Select } from '@/components/ui/Select'
import { errorMessage } from '@/lib/errors'
import { ROLE, ROLE_LABELS } from '@/lib/roles'
import { useBranches, useResetTotp, useSaveUser } from '../hooks/useAdmin'
import { useToast } from '@/components/ui/toast-context'

const ROLES = Object.keys(ROLE_LABELS) as Role[]

export function UserForm({ user, onDone }: { user: User | null; onDone: () => void }) {
  const save = useSaveUser()
  const toast = useToast()
  const saved = { onSuccess: () => { toast.success('Staff member saved'); onDone() } }
  const reset = useResetTotp()
  const { data: branches } = useBranches()
  const [name, setName] = useState(user?.name ?? '')
  const [email, setEmail] = useState(user?.email ?? '')
  const [phone, setPhone] = useState(user?.phone ?? '')
  const [role, setRole] = useState<Role>(user?.role ?? ROLE.CASHIER)
  const [branchId, setBranchId] = useState(user?.branch_id ? String(user.branch_id) : '')
  const [password, setPassword] = useState('')
  const [isActive, setIsActive] = useState(user?.is_active ?? true)
  const errors = fieldErrors(save.error)
  const needsBranch = role !== ROLE.GM

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    const base = {
      name: name.trim(),
      phone: phone.trim() || null,
      role,
      branch_id: needsBranch ? Number(branchId) : null,
      ...(password ? { password } : {}),
    }
    if (user) save.mutate({ id: user.id, input: { ...base, is_active: isActive } }, saved)
    else save.mutate({ input: { ...base, email: email.trim(), password } }, saved)
  }

  return (
    <form className="form" onSubmit={handleSubmit}>
      <FormSection title="Who">
      <Input label="Full name" value={name} onChange={(e) => setName(e.target.value)} required error={errors.name} autoFocus />
      <div className="form-row">
        <Input label="Email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required disabled={!!user} error={errors.email} validate={(v) => (/^\S+@\S+\.\S+$/.test(v) ? null : 'Enter a valid email address')} />
        <Input label="Phone (optional)" value={phone} onChange={(e) => setPhone(e.target.value)} error={errors.phone} />
      </div>
      </FormSection>
      <FormSection title="Access">
      <div className="form-row">
        <Select label="Role" value={role} onChange={(e) => setRole(e.target.value as Role)} error={errors.role}>
          {ROLES.map((r) => (
            <option key={r} value={r}>
              {ROLE_LABELS[r]}
            </option>
          ))}
        </Select>
        {needsBranch && (
          <Select label="Branch" value={branchId} onChange={(e) => setBranchId(e.target.value)} required error={errors.branch_id}>
            <option value="">Choose…</option>
            {branches?.filter((b) => b.is_active || String(b.id) === branchId).map((b) => (
              <option key={b.id} value={b.id}>
                {b.name}
              </option>
            ))}
          </Select>
        )}
      </div>
      </FormSection>
      <FormSection title="Sign-in">
      <Input
        label={user ? 'New password (leave blank to keep)' : 'Password'}
        type="password"
        autoComplete="new-password"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        required={!user}
        minLength={user && !password ? undefined : 8}
        validate={(v) => (v.length >= 8 ? null : 'Use at least 8 characters')}
        error={errors.password}
      />
      {user && <Checkbox label="Active" checked={isActive} onChange={(e) => setIsActive(e.target.checked)} />}
      </FormSection>
      {save.error && Object.keys(errors).length === 0 && <Alert>{errorMessage(save.error)}</Alert>}
      {reset.error && <Alert>{errorMessage(reset.error)}</Alert>}
      <div className="actions">
        {user?.has_totp && (
          <Button
            type="button"
            variant="secondary"
            loading={reset.isPending}
            onClick={() => {
              if (window.confirm(`Reset ${user.name}'s authenticator? They will need to set it up again.`)) reset.mutate(user.id, { onSuccess: () => { toast.success('Authenticator reset'); onDone() } })
            }}
          >
            Reset authenticator
          </Button>
        )}
        <Button type="button" variant="secondary" onClick={onDone}>
          Cancel
        </Button>
        <Button type="submit" loading={save.isPending}>
          Save
        </Button>
      </div>
    </form>
  )
}
