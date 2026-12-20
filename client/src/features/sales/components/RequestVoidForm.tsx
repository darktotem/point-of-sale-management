import { useState, type FormEvent } from 'react'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { errorMessage } from '@/lib/errors'
import { useRequestVoid } from '../hooks/useSales'

export function RequestVoidForm({ saleId, onDone }: { saleId: number; onDone: () => void }) {
  const [reason, setReason] = useState('')
  const request = useRequestVoid()

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    request.mutate({ saleId, reason: reason.trim() }, { onSuccess: onDone })
  }

  return (
    <form className="form" onSubmit={handleSubmit}>
      <Input label="Why is this sale being voided?" value={reason} onChange={(e) => setReason(e.target.value)} required minLength={3} maxLength={500} autoFocus />
      {request.error && <Alert>{errorMessage(request.error)}</Alert>}
      <div className="actions">
        <Button type="button" variant="secondary" onClick={onDone}>
          Cancel
        </Button>
        <Button type="submit" loading={request.isPending} disabled={reason.trim().length < 3}>
          Request void
        </Button>
      </div>
    </form>
  )
}
