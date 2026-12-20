import { useState, type FormEvent } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { stockApi } from '@/api/stock'
import type { Batch } from '@/api/types'
import { Alert } from '@/components/ui/Alert'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Modal } from '@/components/ui/Modal'
import { errorMessage } from '@/lib/errors'

interface ExpiryDateDialogProps {
  batch: Batch | null
  onClose: () => void
}

export function ExpiryDateDialog({ batch, onClose }: ExpiryDateDialogProps) {
  return (
    <Modal open={batch !== null} onClose={onClose} title="Correct batch expiry date">
      {batch && <ExpiryDateForm key={batch.id} batch={batch} onClose={onClose} />}
    </Modal>
  )
}

function ExpiryDateForm({ batch, onClose }: { batch: Batch; onClose: () => void }) {
  const queryClient = useQueryClient()
  const [expiryDate, setExpiryDate] = useState(batch.expiry_date ?? '')
  const mutation = useMutation({
    mutationFn: (expiry_date: string) => stockApi.updateBatchExpiry(batch.id, { expiry_date }),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['stock'] }),
        queryClient.invalidateQueries({ queryKey: ['reports'] }),
      ])
      onClose()
    },
  })

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    mutation.mutate(expiryDate)
  }

  return (
    <form className="form" onSubmit={handleSubmit}>
      <p>
        <strong>{batch.product_name}</strong>
        <br />
        <span className="muted">Update the expiry date for this batch. Past dates are allowed for corrections.</span>
      </p>
      <Input
        label="Expiry date"
        type="date"
        required
        value={expiryDate}
        onChange={(event) => setExpiryDate(event.target.value)}
      />
      {mutation.error && <Alert>{errorMessage(mutation.error)}</Alert>}
      <div className="actions">
        <Button variant="secondary" onClick={onClose}>
          Cancel
        </Button>
        <Button type="submit" loading={mutation.isPending} disabled={!expiryDate}>
          Save date
        </Button>
      </div>
    </form>
  )
}
