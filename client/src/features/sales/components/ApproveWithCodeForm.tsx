import { useState, type FormEvent } from 'react'
import type { VoidRequest } from '@/api/types'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Select } from '@/components/ui/Select'
import { Spinner } from '@/components/ui/Spinner'
import { errorMessage } from '@/lib/errors'
import { ROLE_LABELS } from '@/lib/roles'
import { useApprovers, useApproveWithCode } from '../hooks/useSales'
import { useToast } from '@/components/ui/toast-context'

export function ApproveWithCodeForm({ voidRequest, onDone }: { voidRequest: VoidRequest; onDone: () => void }) {
  const { data: approvers, isPending } = useApprovers(true)
  const approve = useApproveWithCode()
  const toast = useToast()
  const [supervisorId, setSupervisorId] = useState('')
  const [code, setCode] = useState('')

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    approve.mutate({ id: voidRequest.id, supervisorId: Number(supervisorId), code }, {
        onSuccess: () => {
          toast.success('Void approved. Stock returned.')
          onDone()
        },
      },
    )
  }

  if (isPending) return <Spinner />
  if (!approvers || approvers.length === 0) {
    return <Alert tone="info">No supervisor has set up their authenticator yet. Ask a supervisor to approve from the Voids page, or set one up at Account.</Alert>
  }

  return (
    <form className="form" onSubmit={handleSubmit}>
      <Select label="Approved by" value={supervisorId} onChange={(e) => setSupervisorId(e.target.value)} required>
        <option value="">Choose…</option>
        {approvers.map((a) => (
          <option key={a.id} value={a.id}>
            {a.name} ({ROLE_LABELS[a.role]})
          </option>
        ))}
      </Select>
      <Input
        label="6-digit code from their authenticator app"
        inputMode="numeric"
        autoComplete="one-time-code"
        maxLength={6}
        value={code}
        onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))}
        required
        validate={(v) => (v.length === 6 ? null : 'The code has 6 digits')}
      />
      {approve.error && <Alert>{errorMessage(approve.error)}</Alert>}
      <div className="actions">
        <Button type="button" variant="secondary" onClick={onDone}>
          Cancel
        </Button>
        <Button type="submit" loading={approve.isPending} disabled={!supervisorId || code.length !== 6}>
          Approve void
        </Button>
      </div>
    </form>
  )
}
