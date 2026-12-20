import { useState, type FormEvent } from 'react'
import { fieldErrors } from '@/api/client'
import type { Branch } from '@/api/types'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Checkbox } from '@/components/ui/Checkbox'
import { Input } from '@/components/ui/Input'
import { errorMessage } from '@/lib/errors'
import { useSaveBranch } from '../hooks/useAdmin'
import { useToast } from '@/components/ui/toast-context'

export function BranchForm({ branch, onDone }: { branch: Branch | null; onDone: () => void }) {
  const save = useSaveBranch()
  const toast = useToast()
  const [name, setName] = useState(branch?.name ?? '')
  const [location, setLocation] = useState(branch?.location ?? '')
  const [isActive, setIsActive] = useState(branch?.is_active ?? true)
  const errors = fieldErrors(save.error)

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    const input = { name: name.trim(), location: location.trim() || null, ...(branch ? { is_active: isActive } : {}) }
    save.mutate({ id: branch?.id, input }, {
      onSuccess: () => {
        toast.success('Branch saved')
        onDone()
      },
    })
  }

  return (
    <form className="form" onSubmit={handleSubmit}>
      <Input label="Branch name" value={name} onChange={(e) => setName(e.target.value)} required maxLength={120} error={errors.name} autoFocus />
      <Input label="Location (optional)" value={location} onChange={(e) => setLocation(e.target.value)} maxLength={200} error={errors.location} />
      {branch && <Checkbox label="Active" checked={isActive} onChange={(e) => setIsActive(e.target.checked)} />}
      {save.error && Object.keys(errors).length === 0 && <Alert>{errorMessage(save.error)}</Alert>}
      <div className="actions">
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
